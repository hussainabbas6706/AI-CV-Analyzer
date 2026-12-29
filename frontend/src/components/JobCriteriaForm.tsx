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

  return (
    <form onSubmit={submit} className="rounded-xl border border-slate-700 bg-slate-900 p-5">
      <h2 className="text-xl font-semibold">Job criteria</h2>
      <label className="mt-4 block text-sm">
        Position title
        <input value={title} onChange={(event) => setTitle(event.target.value)} className="mt-2 w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2" required />
      </label>
      <label className="mt-4 block text-sm">
        Description
        <textarea value={description} onChange={(event) => setDescription(event.target.value)} className="mt-2 w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2" rows={3} />
      </label>
      <label className="mt-4 block text-sm">
        Minimum years
        <input type="number" min={0} value={criteria.minimum_years_experience} onChange={(event) => setCriteria({ ...criteria, minimum_years_experience: Number(event.target.value) })} className="mt-2 w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2" />
      </label>
      <label className="mt-4 block text-sm">
        Required skills (comma separated)
        <input value={requiredSkills} onChange={(event) => setRequiredSkills(event.target.value)} className="mt-2 w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2" />
      </label>
      <label className="mt-4 block text-sm">
        Preferred skills (comma separated)
        <input value={preferredSkills} onChange={(event) => setPreferredSkills(event.target.value)} className="mt-2 w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2" />
      </label>
      <label className="mt-4 block text-sm">
        Education
        <input value={criteria.education ?? ""} onChange={(event) => setCriteria({ ...criteria, education: event.target.value || null })} className="mt-2 w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2" />
      </label>
      <label className="mt-4 block text-sm">
        Not required (comma separated)
        <input value={notRequired} onChange={(event) => setNotRequired(event.target.value)} className="mt-2 w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2" />
      </label>
      <div className="mt-5 rounded-lg border border-slate-700 p-4">
        <h3 className="font-semibold">Additional requirements</h3>
        <div className="mt-3 grid gap-3 sm:grid-cols-3">
          <input value={requirementText} onChange={(event) => setRequirementText(event.target.value)} placeholder="Requirement" className="rounded-md border border-slate-700 bg-slate-950 px-3 py-2" />
          <input value={requirementType} onChange={(event) => setRequirementType(event.target.value)} placeholder="Type" className="rounded-md border border-slate-700 bg-slate-950 px-3 py-2" />
          <select value={importance} onChange={(event) => setImportance(event.target.value as "mandatory" | "preferred")} className="rounded-md border border-slate-700 bg-slate-950 px-3 py-2">
            <option value="mandatory">Mandatory</option>
            <option value="preferred">Preferred</option>
          </select>
        </div>
        <button type="button" onClick={addRequirement} className="mt-3 rounded-md bg-slate-700 px-3 py-2 text-sm">Add requirement</button>
        <ul className="mt-3 space-y-2 text-sm">
          {criteria.other_requirements.map((item, index) => (
            <li key={`${item.requirement_text}-${index}`} className="flex justify-between rounded-md bg-slate-950 p-2">
              <span>{item.importance}: {item.requirement_text}</span>
              <button type="button" onClick={() => setCriteria({ ...criteria, other_requirements: criteria.other_requirements.filter((_, i) => i !== index) })}>Remove</button>
            </li>
          ))}
        </ul>
      </div>
      <div className="mt-6 flex gap-3">
        <button type="submit" disabled={busy} className="rounded-md bg-cyan-500 px-4 py-2 font-semibold text-slate-950 disabled:opacity-50">
          {busy ? "Saving..." : "Save job"}
        </button>
        <button type="button" onClick={onCancel} className="rounded-md border border-slate-700 px-4 py-2">Cancel</button>
      </div>
    </form>
  );
}
