import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { auditApi } from "@/api/audit";
import type { RunCreate } from "@/api/generated";

type Template = RunCreate["template"];
type Decision = "approved" | "rejected";

export function AuditDashboard() {
  const queryClient = useQueryClient();
  const [template, setTemplate] = useState<Template>("general");
  const [content, setContent] = useState("");
  const [customProvider, setCustomProvider] = useState<"openai_compatible" | "anthropic_compatible">(
    "openai_compatible",
  );
  const [customApiKey, setCustomApiKey] = useState("");
  const [customBaseUrl, setCustomBaseUrl] = useState("https://api.openai.com/v1");
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);

  const runsQuery = useQuery({ queryKey: ["runs"], queryFn: auditApi.listRuns });
  const selectedRunQuery = useQuery({
    queryKey: ["run", selectedRunId],
    queryFn: () => auditApi.getRun(selectedRunId ?? ""),
    enabled: selectedRunId !== null,
  });
  const memoriesQuery = useQuery({
    queryKey: ["memories", "pending"],
    queryFn: () => auditApi.listMemories("pending"),
  });
  const skillsQuery = useQuery({
    queryKey: ["skills", "pending"],
    queryFn: () => auditApi.listSkills("pending"),
  });

  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["runs"] });
    void queryClient.invalidateQueries({ queryKey: ["run"] });
    void queryClient.invalidateQueries({ queryKey: ["memories"] });
    void queryClient.invalidateQueries({ queryKey: ["skills"] });
  };

  const createMutation = useMutation({
    mutationFn: (body: RunCreate) => auditApi.createRun(body),
    onSuccess: (run) => {
      setContent("");
      setCustomApiKey("");
      setSelectedRunId(run.id);
      invalidate();
    },
  });
  const reviewRunMutation = useMutation({
    mutationFn: ({ run_id, decision }: { run_id: string; decision: Decision }) =>
      auditApi.reviewRun(run_id, { decision }),
    onSuccess: invalidate,
  });
  const reviewMemoryMutation = useMutation({
    mutationFn: ({ memory_id, decision }: { memory_id: string; decision: Decision }) =>
      auditApi.reviewMemory(memory_id, { decision }),
    onSuccess: invalidate,
  });
  const reviewSkillMutation = useMutation({
    mutationFn: ({ skill_id, decision }: { skill_id: string; decision: Decision }) =>
      auditApi.reviewSkill(skill_id, { decision }),
    onSuccess: invalidate,
  });

  const selectedRun = selectedRunQuery.data;

  return (
    <main className="mx-auto flex max-w-5xl flex-col gap-8 p-8">
      <header>
        <h1 className="text-3xl font-semibold">Multi-Agent Audit</h1>
        <p className="mt-2 text-sm text-gray-600">
          Mistral, OpenAI, dan Anthropic berdiskusi lalu menghasilkan laporan dan proposal memori/skill.
        </p>
      </header>

      <section className="rounded border p-4">
        <h2 className="text-xl font-semibold">New audit</h2>
        <form
          className="mt-4 flex flex-col gap-3"
          onSubmit={(event) => {
            event.preventDefault();
            const credential = customApiKey.trim()
              ? { provider: customProvider, api_key: customApiKey, base_url: customBaseUrl }
              : undefined;
            createMutation.mutate({ template, content, credential });
          }}
        >
          <select
            value={template}
            onChange={(event) => setTemplate(event.target.value as Template)}
            className="rounded border p-2"
          >
            <option value="general">General problem solving</option>
            <option value="code_security">Code & security audit</option>
            <option value="document_process">Document & process audit</option>
          </select>
          <div className="rounded border p-3">
            <p className="text-sm font-medium">Custom provider key (optional)</p>
            <p className="mt-1 text-xs text-gray-600">
              Leave the API key empty to use workspace keys. A custom key is encrypted and used only for this run.
            </p>
            <select
              value={customProvider}
              onChange={(event) =>
                setCustomProvider(event.target.value as "openai_compatible" | "anthropic_compatible")
              }
              className="mt-2 rounded border p-2"
            >
              <option value="openai_compatible">OpenAI-compatible</option>
              <option value="anthropic_compatible">Anthropic-compatible</option>
            </select>
            <input
              type="password"
              value={customApiKey}
              onChange={(event) => setCustomApiKey(event.target.value)}
              placeholder="Custom API key"
              autoComplete="off"
              className="mt-2 w-full rounded border p-2"
            />
            <input
              type="url"
              value={customBaseUrl}
              onChange={(event) => setCustomBaseUrl(event.target.value)}
              required={Boolean(customApiKey)}
              placeholder="https://provider.example/v1"
              className="mt-2 w-full rounded border p-2"
            />
          </div>
          <textarea
            value={content}
            onChange={(event) => setContent(event.target.value)}
            required
            maxLength={100000}
            rows={8}
            placeholder="Paste the problem, code, or document to audit"
            className="rounded border p-2"
          />
          <button
            type="submit"
            disabled={createMutation.isPending || !content.trim()}
            className="rounded bg-black px-4 py-2 text-white disabled:opacity-50"
          >
            {createMutation.isPending ? "Starting…" : "Start audit"}
          </button>
          {createMutation.isError && <p className="text-sm text-red-600">Could not start the audit.</p>}
        </form>
      </section>

      <section>
        <h2 className="text-xl font-semibold">Runs</h2>
        {runsQuery.isLoading && <p>Loading runs…</p>}
        {runsQuery.isError && <p className="text-sm text-red-600">Could not load runs.</p>}
        <div className="mt-3 flex flex-wrap gap-2">
          {runsQuery.data?.map((run) => (
            <button
              key={run.id}
              onClick={() => setSelectedRunId(run.id)}
              className="rounded border px-3 py-2 text-left text-sm"
            >
              <span className="block font-medium">{run.template}</span>
              <span className="block text-gray-600">{run.status}</span>
            </button>
          ))}
        </div>
      </section>

      {selectedRun && (
        <section className="rounded border p-4">
          <h2 className="text-xl font-semibold">Run {selectedRun.id}</h2>
          <p className="mt-1 text-sm">Status: {selectedRun.status}</p>
          {selectedRun.status === "awaiting_review" && (
            <div className="mt-3 flex gap-2">
              <button
                onClick={() => reviewRunMutation.mutate({ run_id: selectedRun.id, decision: "approved" })}
                className="rounded bg-green-700 px-3 py-2 text-white"
              >
                Approve report
              </button>
              <button
                onClick={() => reviewRunMutation.mutate({ run_id: selectedRun.id, decision: "rejected" })}
                className="rounded bg-red-700 px-3 py-2 text-white"
              >
                Reject report
              </button>
            </div>
          )}
          <h3 className="mt-4 font-medium">Report</h3>
          <pre className="mt-2 overflow-auto rounded bg-gray-100 p-3 text-xs">
            {selectedRun.report ? JSON.stringify(selectedRun.report, null, 2) : "No report yet"}
          </pre>
          <details className="mt-3">
            <summary className="cursor-pointer font-medium">Transcript</summary>
            <pre className="mt-2 overflow-auto rounded bg-gray-100 p-3 text-xs">
              {selectedRun.transcript ? JSON.stringify(selectedRun.transcript, null, 2) : "No transcript yet"}
            </pre>
          </details>
        </section>
      )}

      <section>
        <h2 className="text-xl font-semibold">Pending memories</h2>
        <div className="mt-3 flex flex-col gap-3">
          {memoriesQuery.data?.map((memory) => (
            <div key={memory.id} className="rounded border p-3">
              <p className="text-sm font-medium">{memory.kind}</p>
              <p className="mt-1 text-sm">{memory.content}</p>
              <div className="mt-2 flex gap-2">
                <button
                  onClick={() => reviewMemoryMutation.mutate({ memory_id: memory.id, decision: "approved" })}
                  className="rounded bg-green-700 px-3 py-1 text-white"
                >
                  Approve
                </button>
                <button
                  onClick={() => reviewMemoryMutation.mutate({ memory_id: memory.id, decision: "rejected" })}
                  className="rounded bg-red-700 px-3 py-1 text-white"
                >
                  Reject
                </button>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section>
        <h2 className="text-xl font-semibold">Pending skills</h2>
        <div className="mt-3 flex flex-col gap-3">
          {skillsQuery.data?.map((skill) => (
            <div key={skill.id} className="rounded border p-3">
              <p className="text-sm font-medium">{skill.name} v{skill.version}</p>
              <p className="mt-1 text-sm">{skill.description}</p>
              <div className="mt-2 flex gap-2">
                <button
                  onClick={() => reviewSkillMutation.mutate({ skill_id: skill.id, decision: "approved" })}
                  className="rounded bg-green-700 px-3 py-1 text-white"
                >
                  Approve
                </button>
                <button
                  onClick={() => reviewSkillMutation.mutate({ skill_id: skill.id, decision: "rejected" })}
                  className="rounded bg-red-700 px-3 py-1 text-white"
                >
                  Reject
                </button>
              </div>
            </div>
          ))}
        </div>
      </section>
    </main>
  );
}
