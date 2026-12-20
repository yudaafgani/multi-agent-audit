import {
  memoriesListMemoriesRoute,
  memoriesReviewMemory,
  runsCreateRun,
  runsGetRun,
  runsListRuns,
  runsReviewRun,
  skillsListSkillsRoute,
  skillsReviewSkill,
} from "@/api/generated";
import type { DecisionRequest, RunCreate } from "@/api/generated";

export const auditApi = {
  listRuns: () => runsListRuns({ throwOnError: true }),
  getRun: (run_id: string) => runsGetRun({ path: { run_id }, throwOnError: true }),
  createRun: (body: RunCreate) => runsCreateRun({ body, throwOnError: true }),
  reviewRun: (run_id: string, body: DecisionRequest) =>
    runsReviewRun({ path: { run_id }, body, throwOnError: true }),
  listMemories: (status?: "pending" | "approved" | "rejected") =>
    memoriesListMemoriesRoute({ query: { status }, throwOnError: true }),
  reviewMemory: (memory_id: string, body: DecisionRequest) =>
    memoriesReviewMemory({ path: { memory_id }, body, throwOnError: true }),
  listSkills: (status?: "pending" | "approved" | "rejected" | "retired") =>
    skillsListSkillsRoute({ query: { status }, throwOnError: true }),
  reviewSkill: (skill_id: string, body: DecisionRequest) =>
    skillsReviewSkill({ path: { skill_id }, body, throwOnError: true }),
};
