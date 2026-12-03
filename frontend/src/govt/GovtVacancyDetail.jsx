/**
 * Vacancy Detail Drawer / Modal for Government Jobs Portal.
 * Displays all extracted notification fields ("Not specified" for nulls),
 * separate Eligibility vs Relevance breakdowns, official links, and user actions.
 */
import { useState } from "react";

function fmtDate(iso) {
    if (!iso) return "Not specified";
    return new Date(iso).toLocaleDateString("en-IN", {
        day: "numeric",
        month: "short",
        year: "numeric",
    });
}

function SpecRow({ label, value }) {
    return (
        <div className="border-b border-zinc-800/60 py-2 sm:grid sm:grid-cols-[170px_1fr] sm:gap-3">
            <dt className="text-xs font-medium text-zinc-500">{label}</dt>
            <dd className="mt-0.5 text-xs text-zinc-200 sm:mt-0">
                {value !== null && value !== undefined && value !== "" ? value : "Not specified"}
            </dd>
        </div>
    );
}

const ACTION_BTNS = [
    ["saved", "Save Job", "Saved"],
    ["interested", "Interested", "Interested ✓"],
    ["not_interested", "Not Interested", "Hidden"],
    ["applied", "Mark Applied", "Applied ✓"],
    ["not_eligible", "Mark Not Eligible", "Not Eligible"],
];

export default function GovtVacancyDetail({ vacancy, track = {}, onClose, onTrack }) {
    const [notes, setNotes] = useState(track.notes || "");
    const [savedNotesMsg, setSavedNotesMsg] = useState("");

    const saveNotes = async () => {
        await onTrack(vacancy.vacancy_key, { notes });
        setSavedNotesMsg("Saved");
        setTimeout(() => setSavedNotesMsg(""), 1500);
    };

    return (
        <div className="fixed inset-0 z-50 flex justify-end" role="dialog" aria-modal="true">
            <button
                type="button"
                onClick={onClose}
                className="fixed inset-0 bg-black/75"
                aria-label="Close vacancy details"
            />
            <div className="relative z-10 flex h-full w-full max-w-2xl flex-col border-l border-zinc-800 bg-zinc-950 shadow-2xl">
                <header className="flex items-start justify-between gap-3 border-b border-zinc-800 px-5 py-4">
                    <div className="min-w-0">
                        <h2 className="text-base font-semibold text-zinc-100">{vacancy.title}</h2>
                        <p className="mt-0.5 text-xs text-zinc-400">
                            {vacancy.organization}
                            {vacancy.department ? ` · ${vacancy.department}` : ""}
                        </p>
                    </div>
                    <button
                        type="button"
                        onClick={onClose}
                        className="shrink-0 rounded-lg px-2.5 py-1 text-xs text-zinc-400 ring-1 ring-zinc-800 hover:bg-zinc-800"
                    >
                        Close
                    </button>
                </header>

                <div className="flex-1 overflow-y-auto px-5 py-4 space-y-5">
                    {/* Verification Links */}
                    <div className="flex flex-wrap gap-2">
                        {vacancy.application_url && (
                            <a
                                href={vacancy.application_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="rounded-lg bg-emerald-500 px-3.5 py-2 text-xs font-semibold text-zinc-950 hover:bg-emerald-400"
                            >
                                Official Apply / Portal →
                            </a>
                        )}
                        {vacancy.notification_url && (
                            <a
                                href={vacancy.notification_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="rounded-lg bg-zinc-900 px-3 py-2 text-xs font-medium text-zinc-200 ring-1 ring-zinc-800 hover:bg-zinc-800"
                            >
                                Official Notification
                            </a>
                        )}
                        {vacancy.pdf_url && (
                            <a
                                href={vacancy.pdf_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="rounded-lg bg-zinc-900 px-3 py-2 text-xs font-medium text-zinc-200 ring-1 ring-zinc-800 hover:bg-zinc-800"
                            >
                                Notification PDF
                            </a>
                        )}
                        {vacancy.source_website && (
                            <a
                                href={vacancy.source_website}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="rounded-lg bg-zinc-900 px-3 py-2 text-xs font-medium text-zinc-400 ring-1 ring-zinc-800 hover:text-zinc-200"
                            >
                                Source Website
                            </a>
                        )}
                    </div>

                    {/* Eligibility & Relevance Split */}
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                        <div className="rounded-lg border border-zinc-800 bg-zinc-900/40 p-3.5">
                            <p className="text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
                                Eligibility Assessment
                            </p>
                            <p className="mt-1 text-sm font-semibold text-zinc-100">
                                {vacancy.eligibility_status.replace(/_/g, " ").toUpperCase()}
                            </p>
                            {vacancy.eligibility_reasons?.length > 0 && (
                                <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-zinc-300">
                                    {vacancy.eligibility_reasons.map((r, i) => (
                                        <li key={i}>{r}</li>
                                    ))}
                                </ul>
                            )}
                            {vacancy.eligibility_missing_info?.length > 0 && (
                                <div className="mt-2.5 rounded border border-amber-500/20 bg-amber-500/10 p-2 text-[11px] text-amber-200">
                                    <p className="font-semibold">Missing / Verify:</p>
                                    <ul className="mt-0.5 list-disc pl-4">
                                        {vacancy.eligibility_missing_info.map((m, i) => (
                                            <li key={i}>{m}</li>
                                        ))}
                                    </ul>
                                </div>
                            )}
                        </div>

                        <div className="rounded-lg border border-zinc-800 bg-zinc-900/40 p-3.5">
                            <p className="text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
                                Relevance Score
                            </p>
                            <p className="mt-1 font-mono text-sm font-semibold text-zinc-100">
                                {Math.round(vacancy.relevance_score ?? 0)}/100 ({vacancy.relevance_tier})
                            </p>
                            {vacancy.relevance_reasons?.length > 0 && (
                                <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-zinc-300">
                                    {vacancy.relevance_reasons.map((r, i) => (
                                        <li key={i}>{r}</li>
                                    ))}
                                </ul>
                            )}
                        </div>
                    </div>

                    {/* Tracking Actions */}
                    <div className="rounded-lg border border-zinc-800 bg-zinc-900/30 p-3.5">
                        <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
                            Actions &amp; Notes
                        </p>
                        <div className="flex flex-wrap gap-1.5">
                            {ACTION_BTNS.map(([key, idle, active]) => {
                                const on = !!track[key];
                                return (
                                    <button
                                        key={key}
                                        type="button"
                                        onClick={() => onTrack(vacancy.vacancy_key, { [key]: !on })}
                                        className={`rounded-md px-2.5 py-1.5 text-xs font-medium ring-1 ring-inset ${
                                            on
                                                ? "bg-emerald-500/20 text-emerald-200 ring-emerald-500/40"
                                                : "bg-zinc-900 text-zinc-400 ring-zinc-800 hover:text-zinc-200"
                                        }`}
                                    >
                                        {on ? active : idle}
                                    </button>
                                );
                            })}
                        </div>
                        <div className="mt-3 flex gap-2">
                            <input
                                type="text"
                                value={notes}
                                onChange={(e) => setNotes(e.target.value)}
                                placeholder="Add personal notes (e.g. exam center, fee, syllabus reminder)..."
                                className="flex-1 rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-1.5 text-xs text-zinc-100 placeholder-zinc-600 outline-none focus:border-zinc-600"
                            />
                            <button
                                type="button"
                                onClick={saveNotes}
                                className="rounded-lg bg-zinc-800 px-3 py-1.5 text-xs font-medium text-zinc-100 hover:bg-zinc-700"
                            >
                                {savedNotesMsg || "Save Note"}
                            </button>
                        </div>
                    </div>

                    {/* Extracted Notification Details */}
                    <div>
                        <h3 className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
                            Extracted Vacancy Specifications
                        </h3>
                        <dl>
                            <SpecRow label="Notification Number" value={vacancy.notification_number} />
                            <SpecRow label="Category / Sector" value={`${vacancy.govt_category} · ${vacancy.sector}`} />
                            <SpecRow
                                label="Role Type"
                                value={
                                    vacancy.is_technical === true
                                        ? "Technical"
                                        : vacancy.is_technical === false
                                        ? "Non-Technical"
                                        : "Not specified"
                                }
                            />
                            <SpecRow label="Location" value={vacancy.location} />
                            <SpecRow label="Vacancies Count" value={vacancy.vacancies_count} />
                            <SpecRow label="Minimum Qualification" value={vacancy.min_qualification} />
                            <SpecRow label="Required Degree" value={vacancy.required_degree} />
                            <SpecRow label="Specialization / Branch" value={vacancy.required_specialization} />
                            <SpecRow
                                label="Qualifications Listed"
                                value={
                                    vacancy.educational_qualifications?.length
                                        ? vacancy.educational_qualifications.join(", ")
                                        : "Not specified"
                                }
                            />
                            <SpecRow
                                label="Age Limits"
                                value={
                                    vacancy.min_age || vacancy.max_age
                                        ? `${vacancy.min_age ?? "?"} – ${vacancy.max_age ?? "?"} years`
                                        : "Not specified"
                                }
                            />
                            <SpecRow label="Age Relaxation" value={vacancy.age_relaxation} />
                            <SpecRow label="Experience Required" value={vacancy.experience_required} />
                            <SpecRow label="Salary / Pay Level" value={vacancy.salary_pay_level} />
                            <SpecRow label="Application Fee" value={vacancy.application_fee} />
                            <SpecRow label="Selection Process" value={vacancy.selection_process} />
                            <SpecRow label="Examination Details" value={vacancy.exam_details} />
                            <SpecRow label="Opening Date" value={fmtDate(vacancy.opening_date)} />
                            <SpecRow label="Closing Date" value={fmtDate(vacancy.closing_date)} />
                            <SpecRow label="Qual. Cutoff Date" value={fmtDate(vacancy.qualification_cutoff_date)} />
                            <SpecRow label="Posted Date" value={fmtDate(vacancy.posted_date)} />
                            <SpecRow label="Last Updated" value={fmtDate(vacancy.last_updated_date)} />
                            <SpecRow label="Discovered Date" value={fmtDate(vacancy.last_discovered_date)} />
                            <SpecRow label="Summary / Description" value={vacancy.description} />
                        </dl>
                    </div>
                </div>
            </div>
        </div>
    );
}
