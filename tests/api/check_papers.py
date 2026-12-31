"""Uploading a resume, picking out topics, and strategies in the report."""
import io
import json
import unittest
import zipfile
from unittest import mock

from tests.api.support import REPORT, V1, new_client, sign_up

from app.database import SessionLocal
from app.models import Interview, InterviewEvaluation
from app.models.interview import InterviewStatus
from app.models.interview_message import InterviewMessage, Speaker
from app.services import evaluation

WORDS = "Built a churn model with gradient boosting in Python for a telecom company"


def docx(xml: str) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", xml)
    return out.getvalue()


def word(*lines) -> bytes:
    body = "".join(f"<w:p><w:r><w:t>{line}</w:t></w:r></w:p>" for line in lines)
    return docx(f'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>{body}</w:body></w:document>')


def pdf(text: str) -> bytes:
    stream = f"BT /F1 12 Tf 40 700 Td ({text}) Tj ET".encode()
    parts = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
             b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 600 800]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
             b"<</Length %d>>stream\n%s\nendstream" % (len(stream), stream), b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    out, places = b"%PDF-1.4\n", []
    for i, part in enumerate(parts, 1):
        places.append(len(out))
        out += b"%d 0 obj%s endobj\n" % (i, part)
    table = b"".join(b"%010d 00000 n \n" % p for p in places)
    return out + b"xref\n0 6\n0000000000 65535 f \n" + table + b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % len(out)


class Papers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = new_client()
        sign_up(cls.client, "papers@example.com", "Pat")

    def upload(self, data):
        return self.client.post(f"{V1}/documents/text", content=data, headers={"Content-Type": "application/octet-stream"})

    def test_reads_pdf_word_and_text(self):
        for data in (pdf(WORDS), word("Pat", WORDS), WORDS.encode()):
            r = self.upload(data)
            self.assertEqual(r.status_code, 200, r.text)
            self.assertIn(WORDS, r.json()["text"])

    def test_says_what_is_wrong_with_a_file(self):
        bomb = docx("<a>" + " " * 11_000_000 + "</a>")
        entity = docx('<!DOCTYPE a [<!ENTITY x "y">]><a>&x;</a>')
        for data, says in ((b"\x89PNG\0\0\0", "Only PDF"), (pdf(""), "no text"), (b"%PDF-1.4 broken", "paste the text"), (b"PK broken", "couldn't be opened"),
                           (bomb, "couldn't be opened"), (entity, "couldn't be opened"), (b"a" * (5 * 1024 * 1024 + 1), "over 5 MB")):
            r = self.upload(data)
            self.assertEqual(r.status_code, 422, data[:20])
            self.assertIn(says, r.json()["detail"])

    def test_needs_an_account(self):
        stranger = new_client()
        self.assertEqual(stranger.post(f"{V1}/documents/text", content=b"x").status_code, 401)
        self.assertEqual(stranger.post(f"{V1}/topics", json={"source": "job", "text": WORDS}).status_code, 401)

    def test_topics_go_into_the_interview(self):
        reply = json.dumps({"topics": [{"topic": "the churn model", "quote": "churn model with gradient boosting"}]})
        with mock.patch("app.services.evaluation._call_ollama", return_value=reply):
            topics = self.client.post(f"{V1}/topics", json={"source": "resume", "text": WORDS, "job_role": "Data Scientist"}).json()
        self.assertEqual(topics, [{"source": "resume", "topic": "the churn model", "quote": WORDS}])
        made = self.client.post(f"{V1}/interviews", json={"job_role": "Data Scientist", "minutes": 10, "resume_text": WORDS, "focus": topics})
        self.assertEqual(made.status_code, 201, made.text)
        self.assertEqual(made.json()["topics"][1], "the churn model")

    def test_a_model_that_is_away_is_explained(self):
        with mock.patch("app.services.evaluation._call_ollama", side_effect=RuntimeError("away")), self.assertLogs("uvicorn.error", "ERROR"):
            r = self.client.post(f"{V1}/topics", json={"source": "job", "text": WORDS})
        self.assertEqual(r.status_code, 503)

    def finished(self, model):
        made = self.client.post(f"{V1}/interviews", json={"job_role": "Data Scientist", "minutes": 5}).json()["id"]
        with SessionLocal() as db:
            db.get(Interview, made).status = InterviewStatus.COMPLETED
            for n, (who, text) in enumerate([(Speaker.AI, "How did you check that it worked?"), (Speaker.USER, "We looked at recall every week with the support team.")]):
                db.add(InterviewMessage(interview_id=made, speaker=who, content=text, sequence_number=n))
            db.add(InterviewEvaluation(interview_id=made, user_id=db.get(Interview, made).user_id, status="PENDING"))
            db.commit()
        with mock.patch("app.services.evaluation._call_ollama", side_effect=model):
            evaluation.run_evaluation(made)
        return made, self.client.get(f"{V1}/interviews/{made}/report").json()

    @staticmethod
    def model(messages, form="json", *_):
        if form == "json":
            return json.dumps({**json.loads(REPORT), "question_feedback": [
                {"question": "How did you check that it worked?", "answer_summary": "Recall.", "feedback": "Say how much.", "score": 50}]})
        if "plans" in form["properties"]:
            return json.dumps({"plans": [{"step1": ["the support team"], "step2": ["recall per week"], "step3": ["missed customers"], "step4": ["fewer cancellations"]}]})
        return "{}"

    def test_a_report_and_its_practice_question_have_a_strategy(self):
        made, report = self.finished(self.model)
        self.assertEqual(report["status"], "COMPLETED")
        self.assertFalse(report["adding_cues"])
        plan = report["questions"][0]["strategy"]
        self.assertEqual((plan["kind"], plan["steps"][1]["cues"]), ("story", ["recall per week"]))
        saved = next(q for q in self.client.get(f"{V1}/practice").json() if q["interview_id"] == made)
        self.assertEqual(saved["strategy"], plan)

    def test_without_cues_the_report_is_still_fine(self):
        def fails_on_cues(messages, form="json", *_):
            if form != "json" and "plans" in form["properties"]:
                raise RuntimeError("away")
            return self.model(messages, form)
        with self.assertLogs("uvicorn.error", "WARNING"):
            _, report = self.finished(fails_on_cues)
        self.assertEqual(report["status"], "COMPLETED")
        self.assertEqual([s["cues"] for s in report["questions"][0]["strategy"]["steps"]], [[], [], [], []])

    def test_a_report_being_worked_on_is_not_started_again(self):
        made, _ = self.finished(self.model)
        with mock.patch("app.api.interviews.is_running", return_value=True):
            self.assertTrue(self.client.get(f"{V1}/interviews/{made}/report").json()["adding_cues"])
            self.assertEqual(self.client.post(f"{V1}/interviews/{made}/report").status_code, 409)


if __name__ == "__main__":
    unittest.main()
