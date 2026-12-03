import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";

import { env } from "../env";

interface LabParameter {
  name: string;
  value: string;
  unit: string | null;
  reference_range: string | null;
  status: string;
}

interface LabReportAnalysis {
  report_title: string | null;
  patient_name: string | null;
  parameters: LabParameter[];
  summary: string;
}

const API_BASE = env.VITE_API_URL.replace(/\/+$/u, "");

const STATUS_STYLES: Record<string, string> = {
  normal: "bg-green-100 text-green-800",
  high: "bg-red-100 text-red-800",
  low: "bg-red-100 text-red-800",
  borderline: "bg-yellow-100 text-yellow-800",
  unknown: "bg-gray-100 text-gray-700",
};

const LANGUAGES = ["English", "Hindi", "Marathi", "Tamil", "Telugu", "Bengali", "Gujarati"];

const readFileAsBase64 = (file: File): Promise<string> =>
  new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const result = String(reader.result ?? "");
      resolve(result.slice(result.indexOf(",") + 1));
    };
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(file);
  });

const LabReportPage = () => {
  const [file, setFile] = useState<File | null>(null);
  const [language, setLanguage] = useState("English");
  const [email, setEmail] = useState(() =>
    typeof localStorage === "undefined" ? "" : (localStorage.getItem("lab-report-email") ?? "")
  );
  const [analysis, setAnalysis] = useState<LabReportAnalysis | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const analyze = async () => {
    if (!file) {
      setMessage("Choose a lab report PDF first.");
      return;
    }
    setBusy(true);
    setMessage(null);
    setAnalysis(null);
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("language", language);
      const response = await fetch(`${API_BASE}/api/v1/lab_report/analyze`, { method: "POST", body: form });
      if (!response.ok) {
        const detail = (await response.json().catch(() => null)) as { detail?: string } | null;
        throw new Error(detail?.detail ?? `The analysis failed (${response.status}).`);
      }
      setAnalysis((await response.json()) as LabReportAnalysis);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "The analysis failed.");
    } finally {
      setBusy(false);
    }
  };

  const emailSummary = async () => {
    if (!analysis || !file) return;
    if (!email) {
      setMessage("Enter your email address first.");
      return;
    }
    if (typeof localStorage !== "undefined") {
      localStorage.setItem("lab-report-email", email);
    }
    setBusy(true);
    setMessage(null);
    try {
      const response = await fetch(`${API_BASE}/api/v1/lab_report/email`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          to: email,
          analysis,
          pdf_filename: file.name,
          pdf_base64: await readFileAsBase64(file),
        }),
      });
      if (!response.ok) {
        const detail = (await response.json().catch(() => null)) as { detail?: string } | null;
        throw new Error(detail?.detail ?? `Sending failed (${response.status}).`);
      }
      setMessage(`Sent to ${email}. Check your inbox.`);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Sending failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="mx-auto flex min-h-full max-w-3xl flex-col gap-6 p-8">
      <header>
        <h1 className="text-3xl font-semibold">Lab report summarizer</h1>
        <p className="mt-1 text-gray-600">
          Upload a lab report PDF. You get the key numbers and a simple summary, and it can be emailed to you.
        </p>
      </header>

      <section className="flex flex-col gap-3 rounded-lg border border-gray-200 p-4">
        <input
          type="file"
          accept="application/pdf"
          onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          className="text-sm"
        />
        <div className="flex flex-wrap items-center gap-3">
          <label className="text-sm text-gray-700">
            Summary language{" "}
            <select
              value={language}
              onChange={(event) => setLanguage(event.target.value)}
              className="ml-1 rounded border border-gray-300 px-2 py-1 text-sm"
            >
              {LANGUAGES.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            onClick={analyze}
            disabled={busy || !file}
            className="rounded bg-blue-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
          >
            {busy ? "Working…" : "Analyze report"}
          </button>
        </div>
      </section>

      {message && <p className="text-sm text-gray-800">{message}</p>}

      {analysis && (
        <>
          <section className="rounded-lg border border-gray-200 p-4">
            <h2 className="text-xl font-semibold">Simple summary</h2>
            {analysis.report_title && <p className="mt-1 text-sm text-gray-500">{analysis.report_title}</p>}
            <p className="mt-2 whitespace-pre-line text-lg leading-relaxed">{analysis.summary}</p>
          </section>

          <section className="rounded-lg border border-gray-200 p-4">
            <h2 className="text-xl font-semibold">Key parameters</h2>
            <table className="mt-2 w-full text-left text-sm">
              <thead>
                <tr className="border-b text-gray-500">
                  <th className="py-1 pr-2">Test</th>
                  <th className="py-1 pr-2">Result</th>
                  <th className="py-1 pr-2">Normal range</th>
                  <th className="py-1">Status</th>
                </tr>
              </thead>
              <tbody>
                {analysis.parameters.map((parameter) => (
                  <tr key={parameter.name} className="border-b last:border-0">
                    <td className="py-1 pr-2">{parameter.name}</td>
                    <td className="py-1 pr-2">
                      {parameter.value}
                      {parameter.unit ? ` ${parameter.unit}` : ""}
                    </td>
                    <td className="py-1 pr-2">{parameter.reference_range ?? "—"}</td>
                    <td className="py-1">
                      <span
                        className={`rounded px-2 py-0.5 text-xs font-medium ${STATUS_STYLES[parameter.status] ?? STATUS_STYLES.unknown}`}
                      >
                        {parameter.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          <section className="flex flex-wrap items-center gap-3 rounded-lg border border-gray-200 p-4">
            <input
              type="email"
              placeholder="Your email address"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              className="w-64 rounded border border-gray-300 px-3 py-2 text-sm"
            />
            <button
              type="button"
              onClick={emailSummary}
              disabled={busy || !email}
              className="rounded bg-green-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
            >
              {busy ? "Working…" : "Email me the summary and PDF"}
            </button>
          </section>
        </>
      )}
    </main>
  );
};

export const Route = createFileRoute("/")({
  component: LabReportPage,
});
