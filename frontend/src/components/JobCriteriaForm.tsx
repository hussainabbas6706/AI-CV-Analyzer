import { useState, type FormEvent } from "react";

import type { Criteria, Job, Requirement } from "../api/client";

type Props = {
  initialJob?: Job;
  busy: boolean;
  onCancel: () => void;
  onSubmit: (title: string, description: string, criteria: Criteria) => Promise<void>;
};

const emptyCriteria: Criteria = {
  minimum_years_experience: 0,
  required_skills: [],
  preferred_skills: [],
  education: null,
  not_required: [],
  other_requirements: [],
};

function toList(value: string) {
  return value.split(",").map((item) => item.trim()).filter(Boolean);
}

export function JobCriteriaForm({ initialJob, busy, onCancel, onSubmit }: Props) {
  const initial = initialJob?.criteria?.criteria;
  const initialCriteria: Criteria = initial
    ? {
        ...initial,
        other_requirements: initialJob?.criteria?.requirements ?? [],
      }
    : emptyCriteria;
  const [title, setTitle] = useState(initialJob?.title ?? "");
  const [description, setDescription] = useState(initialJob?.description ?? "");
  const [criteria, setCriteria] = useState<Criteria>(initialCriteria);
  const [requiredSkills, setRequiredSkills] = useState(initial?.required_skills.join(", ") ?? "");
  const [preferredSkills, setPreferredSkills] = useState(initial?.preferred_skills.join(", ") ?? "");
  const [notRequired, setNotRequired] = useState(initial?.not_required.join(", ") ?? "");
  const [requirementText, setRequirementText] = useState("");
  const [requirementType, setRequirementType] = useState("experience");
  const [importance, setImportance] = useState<"mandatory" | "preferred">("mandatory");

  async function submit(event: FormEvent) {
    event.preventDefault();
    await onSubmit(title, description, {
      ...criteria,
      required_skills: toList(requiredSkills),
      preferred_skills: toList(preferredSkills),
      not_required: toList(notRequired),
    });
  }

  function addRequirement() {
    if (!requirementText.trim()) return;
    const requirement: Requirement = {
      requirement_text: requirementText.trim(),
      requirement_type: requirementType,
      importance,
    };
    setCriteria({ ...criteria, other_requirements: [...criteria.other_requirements, requirement] });
    setRequirementText("");
  }

  const inputClass =
    "mt-1.5 w-full rounded-lg border border-slate-700 bg-slate-950/90 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 outline-none transition focus:border-cyan-500 focus:ring-1 focus:ring-cyan-500/40";

  return (
    <form onSubmit={submit} className="rounded-xl border border-slate-800 bg-slate-900/80 p-6 shadow-sm">
      <div className="flex items-center justify-between border-b border-slate-800 pb-4">
        <div>
          <h2 className="text-lg font-semibold text-white">
            {initialJob ? `Edit: ${initialJob.title}` : "New Job Position"}
          </h2>
          <p className="mt-0.5 text-xs text-slate-400">
            Saving updates the active criteria version for future CV evaluations.
          </p>
        </div>
      </div>

      <div className="mt-5 grid gap-4 sm:grid-cols-2">
        <label className="block text-xs font-medium uppercase tracking-wider text-slate-400 sm:col-span-2">
          Position title
          <input value={title} onChange={(event) => setTitle(event.target.value)} placeholder="e.g. Full-Stack Developer" className={inputClass} required />
        </label>
        <label className="block text-xs font-medium uppercase tracking-wider text-slate-400 sm:col-span-2">
          Description
          <textarea value={description} onChange={(event) => setDescription(event.target.value)} placeholder="Brief summary of the role..." className={inputClass} rows={2} />
        </label>
        <label className="block text-xs font-medium uppercase tracking-wider text-slate-400">
          Minimum years experience
          <input type="number" min={0} value={criteria.minimum_years_experience} onChange={(event) => setCriteria({ ...criteria, minimum_years_experience: Number(event.target.value) })} className={inputClass} />
        </label>
        <label className="block text-xs font-medium uppercase tracking-wider text-slate-400">
          Education
          <input value={criteria.education ?? ""} onChange={(event) => setCriteria({ ...criteria, education: event.target.value || null })} placeholder="e.g. BSc Computer Science" className={inputClass} />
        </label>
        <label className="block text-xs font-medium uppercase tracking-wider text-slate-400">
          Required skills (comma separated)
          <input value={requiredSkills} onChange={(event) => setRequiredSkills(event.target.value)} placeholder="TypeScript, React, Node.js, PostgreSQL" className={inputClass} />
        </label>
        <label className="block text-xs font-medium uppercase tracking-wider text-slate-400">
          Preferred skills (comma separated)
          <input value={preferredSkills} onChange={(event) => setPreferredSkills(event.target.value)} placeholder="Next.js, Docker, Redis" className={inputClass} />
        </label>
        <label className="block text-xs font-medium uppercase tracking-wider text-slate-400 sm:col-span-2">
          Not required (comma separated — will not penalize)
          <input value={notRequired} onChange={(event) => setNotRequired(event.target.value)} placeholder="Python, Kubernetes" className={inputClass} />
        </label>
      </div>

      <div className="mt-5 rounded-lg border border-slate-800 bg-slate-950/50 p-4">
        <h3 className="text-sm font-semibold text-slate-200">Additional requirements</h3>
        <div className="mt-3 grid gap-2.5 sm:grid-cols-4">
          <input value={requirementText} onChange={(event) => setRequirementText(event.target.value)} placeholder="e.g. Scalable web apps" className={`${inputClass} mt-0 sm:col-span-2`} />
          <input value={requirementType} onChange={(event) => setRequirementType(event.target.value)} placeholder="Type" className={`${inputClass} mt-0`} />
          <select value={importance} onChange={(event) => setImportance(event.target.value as "mandatory" | "preferred")} className={`${inputClass} mt-0`}>
            <option value="mandatory">Mandatory</option>
            <option value="preferred">Preferred</option>
          </select>
        </div>
        <button type="button" onClick={addRequirement} className="mt-3 rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:bg-slate-700">
          + Add requirement
        </button>
        {criteria.other_requirements.length > 0 && (
          <ul className="mt-3 space-y-2 text-sm">
            {criteria.other_requirements.map((item, index) => (
              <li key={`${item.requirement_text}-${index}`} className="flex items-center justify-between gap-3 rounded-lg border border-slate-800 bg-slate-900 px-3 py-2">
                <div className="flex items-center gap-2">
                  <span className={`rounded px-1.5 py-0.5 text-[11px] font-medium uppercase ${item.importance === "mandatory" ? "bg-cyan-500/15 text-cyan-300" : "bg-indigo-500/15 text-indigo-300"}`}>
                    {item.importance}
                  </span>
                  <span className="text-slate-200">{item.requirement_text}</span>
                </div>
                <button type="button" onClick={() => setCriteria({ ...criteria, other_requirements: criteria.other_requirements.filter((_, i) => i !== index) })} className="text-xs text-slate-400 transition hover:text-red-300">
                  Remove
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="mt-6 flex gap-3">
        <button type="submit" disabled={busy} className="rounded-lg bg-cyan-500 px-5 py-2 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:opacity-50">
          {busy ? "Saving..." : "Save job"}
        </button>
        <button type="button" onClick={onCancel} className="rounded-lg border border-slate-700 px-4 py-2 text-sm font-medium text-slate-300 transition hover:bg-slate-800">
          Cancel
        </button>
      </div>
    </form>
  );
}
