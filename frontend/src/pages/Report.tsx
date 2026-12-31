import { useQueryClient } from "@tanstack/react-query";
import { Trash2 } from "lucide-react";
import { useState } from "react";
import { useNavigate, useParams } from "react-router";
import { api } from "../api/client";
import { PrintButton, ReportView, useReport } from "../components/ReportView";
import { Button, ButtonLink, Confirm, Notice } from "../components/ui";
import { useTitle } from "../lib/hooks";

export default function ReportPage() {
  const id = useParams().id!;
  const go = useNavigate();
  const client = useQueryClient();
  const report = useReport(id).data;
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState("");
  useTitle(report ? `${report.interview.job_role} report` : "Report");
  const remove = async () => {
    try {
      await api.remove(id);
      await client.invalidateQueries({ queryKey: ["dashboard"] });
      void go("/dashboard");
    } catch (e) {
      setAsking(false);
      setError((e as Error).message);
    }
  };
  const when = report && new Date(`${report.interview.started_at ?? report.interview.created_at}Z`);
  return (
    <div className="mx-auto max-w-5xl">
      <div className="mb-6 flex flex-wrap items-end gap-4">
        <div className="min-w-0 flex-1 max-sm:basis-full">
          <h1 className="text-3xl font-extrabold">{report?.interview.job_role ?? "Your report"}</h1>
          {when && report && (
            <p className="mt-1 text-muted">
              {when.toLocaleDateString(undefined, { day: "numeric", month: "long", year: "numeric" })} with {report.interview.interviewer.name}
            </p>
          )}
        </div>
        <div className="no-print flex flex-wrap gap-2">
          {report?.status === "COMPLETED" && <PrintButton />}
          <Button look="ghost" size="sm" onClick={() => setAsking(true)}><Trash2 className="size-4" />Delete</Button>
          <ButtonLink size="sm" to={`/setup${report ? `?role=${encodeURIComponent(report.interview.job_role)}` : ""}`}>Practise again</ButtonLink>
        </div>
      </div>
      {error && <div className="mb-4"><Notice>{error}</Notice></div>}
      <ReportView id={id} />
      <Confirm open={asking} title="Delete this interview?" yes="Delete" danger onYes={remove} onNo={() => setAsking(false)}>The transcript and the report are removed for good.</Confirm>
    </div>
  );
}
