/**
 * Personal Eligibility Profile editor modal.
 */
import { useState } from "react";
import { EDUCATION_OPTIONS } from "./filters.js";

export default function GovtProfileModal({ profile, onSave, onClose }) {
    const [form, setForm] = useState({ ...profile });
    const [saving, setSaving] = useState(false);

    const toggleQual = (val) => {
        const cur = form.completed_qualifications || [];
        setForm({
            ...form,
            completed_qualifications: cur.includes(val)
                ? cur.filter((x) => x !== val)
                : [...cur, val],
        });
    };

    const submit = async (e) => {
        e.preventDefault();
        setSaving(true);
        try {
            await onSave({
                ...form,
                graduation_year: Number(form.graduation_year) || 2027,
                experience_years: Number(form.experience_years) || 0,
                dob: form.dob || null,
                gender: form.gender || null,
                category: form.category || null,
            });
            onClose();
        } finally {
            setSaving(false);
        }
    };

    const inp =
        "w-full rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-xs text-zinc-100 outline-none focus:border-zinc-600";

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4" role="dialog" aria-modal="true">
            <form
                onSubmit={submit}
                className="max-h-[90vh] w-full max-w-xl overflow-y-auto rounded-xl border border-zinc-800 bg-zinc-950 p-5 shadow-2xl"
            >
                <div className="flex items-center justify-between border-b border-zinc-800 pb-3">
                    <div>
                        <h2 className="text-sm font-semibold text-zinc-100">Eligibility & Interest Profile</h2>
                        <p className="text-xs text-zinc-500">
                            Sensitive details (DOB, gender, category) are strictly optional.
                        </p>
                    </div>
                    <button type="button" onClick={onClose} className="text-xs text-zinc-400 hover:text-zinc-200">
                        Close
                    </button>
                </div>

                <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <label className="text-xs text-zinc-400">
                        Domicile State
                        <input
                            className={`mt-1 ${inp}`}
                            value={form.domicile_state || ""}
                            onChange={(e) => setForm({ ...form, domicile_state: e.target.value })}
                        />
                    </label>
                    <label className="text-xs text-zinc-400">
                        Highest Completed Qualification
                        <select
                            className={`mt-1 ${inp}`}
                            value={form.highest_completed_qualification || "12th"}
                            onChange={(e) =>
                                setForm({ ...form, highest_completed_qualification: e.target.value })
                            }
                        >
                            {EDUCATION_OPTIONS.map(([val, lbl]) => (
                                <option key={val} value={val}>
                                    {lbl}
                                </option>
                            ))}
                        </select>
                    </label>
                    <label className="text-xs text-zinc-400">
                        Current Education
                        <input
                            className={`mt-1 ${inp}`}
                            value={form.current_education || ""}
                            onChange={(e) => setForm({ ...form, current_education: e.target.value })}
                        />
                    </label>
                    <label className="text-xs text-zinc-400">
                        Expected Graduation Year
                        <input
                            type="number"
                            className={`mt-1 ${inp}`}
                            value={form.graduation_year || 2027}
                            onChange={(e) => setForm({ ...form, graduation_year: e.target.value })}
                        />
                    </label>
                    <label className="text-xs text-zinc-400">
                        Engineering Branch
                        <input
                            className={`mt-1 ${inp}`}
                            value={form.engineering_branch || ""}
                            onChange={(e) => setForm({ ...form, engineering_branch: e.target.value })}
                        />
                    </label>
                    <label className="text-xs text-zinc-400">
                        Experience (Years)
                        <input
                            type="number"
                            step="0.5"
                            className={`mt-1 ${inp}`}
                            value={form.experience_years ?? 0}
                            onChange={(e) => setForm({ ...form, experience_years: e.target.value })}
                        />
                    </label>
                    <label className="text-xs text-zinc-400">
                        Date of Birth (Optional - for age verification)
                        <input
                            type="date"
                            className={`mt-1 ${inp}`}
                            value={form.dob || ""}
                            onChange={(e) => setForm({ ...form, dob: e.target.value })}
                        />
                    </label>
                    <label className="text-xs text-zinc-400">
                        Reservation Category (Optional)
                        <select
                            className={`mt-1 ${inp}`}
                            value={form.category || ""}
                            onChange={(e) => setForm({ ...form, category: e.target.value })}
                        >
                            <option value="">Not specified</option>
                            <option value="General">General / UR</option>
                            <option value="EWS">EWS</option>
                            <option value="OBC">OBC</option>
                            <option value="SC">SC</option>
                            <option value="ST">ST</option>
                            <option value="PwBD">PwBD</option>
                        </select>
                    </label>
                    <label className="text-xs text-zinc-400">
                        Gender (Optional)
                        <select
                            className={`mt-1 ${inp}`}
                            value={form.gender || ""}
                            onChange={(e) => setForm({ ...form, gender: e.target.value })}
                        >
                            <option value="">Not specified</option>
                            <option value="Male">Male</option>
                            <option value="Female">Female</option>
                            <option value="Other">Other</option>
                        </select>
                    </label>
                    <label className="text-xs text-zinc-400">
                        Preferred Locations (comma separated)
                        <input
                            className={`mt-1 ${inp}`}
                            value={(form.preferred_locations || []).join(", ")}
                            onChange={(e) =>
                                setForm({
                                    ...form,
                                    preferred_locations: e.target.value
                                        .split(",")
                                        .map((s) => s.trim())
                                        .filter(Boolean),
                                })
                            }
                        />
                    </label>
                </div>

                <div className="mt-4">
                    <p className="mb-1.5 text-xs text-zinc-400">Completed Qualifications</p>
                    <div className="flex flex-wrap gap-1.5">
                        {EDUCATION_OPTIONS.slice(0, 8).map(([val, lbl]) => {
                            const active = (form.completed_qualifications || []).includes(val);
                            return (
                                <button
                                    key={val}
                                    type="button"
                                    onClick={() => toggleQual(val)}
                                    className={`rounded-md px-2 py-1 text-xs ring-1 ring-inset ${
                                        active
                                            ? "bg-emerald-500/20 text-emerald-200 ring-emerald-500/40"
                                            : "bg-zinc-900 text-zinc-400 ring-zinc-800"
                                    }`}
                                >
                                    {lbl}
                                </button>
                            );
                        })}
                    </div>
                </div>

                <div className="mt-4">
                    <label className="block text-xs text-zinc-400">
                        Excluded Categories / Keywords (comma separated)
                        <input
                            className={`mt-1 ${inp}`}
                            placeholder="e.g. nursing, teaching, stenographer"
                            value={(form.excluded_categories || []).join(", ")}
                            onChange={(e) =>
                                setForm({
                                    ...form,
                                    excluded_categories: e.target.value
                                        .split(",")
                                        .map((s) => s.trim())
                                        .filter(Boolean),
                                })
                            }
                        />
                    </label>
                </div>

                <div className="mt-5 flex justify-end gap-2 border-t border-zinc-800 pt-3">
                    <button
                        type="button"
                        onClick={onClose}
                        className="rounded-lg bg-zinc-900 px-3 py-1.5 text-xs text-zinc-300 ring-1 ring-inset ring-zinc-800"
                    >
                        Cancel
                    </button>
                    <button
                        type="submit"
                        disabled={saving}
                        className="rounded-lg bg-emerald-500 px-4 py-1.5 text-xs font-semibold text-zinc-950 hover:bg-emerald-400 disabled:opacity-50"
                    >
                        {saving ? "Saving & Re-evaluating..." : "Save Profile"}
                    </button>
                </div>
            </form>
        </div>
    );
}
