import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

afterEach(cleanup);
globalThis.IntersectionObserver ??= class { observe() {} unobserve() {} disconnect() {} } as never;
window.matchMedia ??= ((query: string) => ({ matches: false, media: query, addEventListener() {}, removeEventListener() {} })) as never;
HTMLDialogElement.prototype.showModal ??= function (this: HTMLDialogElement) { this.open = true; };
HTMLDialogElement.prototype.close ??= function (this: HTMLDialogElement) { this.open = false; };
