/**
 * High-density advanced filtering sidebar for Government Jobs Portal.
 */
import {
    APP_STATUS_OPTIONS,
    CATEGORY_OPTIONS,
    EDUCATION_OPTIONS,
    ELIGIBILITY_OPTIONS,
    SECTOR_OPTIONS,
} from "./filters.js";

function Section({ title, children }) {
    return (
        <div className="border-b border-zinc-800/80 px-4 py-3">
            <h3 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
                {title}
            </h3>
            {children}
        </div>
    );
}

function ChipGroup({ options, selected, onToggle }) {
    return (
        <div className="flex flex-wrap gap-1.5">
            {options.map(([value, label]) => {
                const active = selected.includes(value);
                return (
                    <button
                        key={value}
                        type="button"
                        aria-pressed={active}
                        onClick={() => onToggle(value)}
                        className={`rounded-md px-2 py-1 text-xs font-medium ring-1 ring-inset transition ${
                            active
                                ? "bg-emerald-500/15 text-emerald-200 ring-emerald-500/40"
                                : "bg-zinc-900 text-zinc-400 ring-zinc-800 hover:bg-zinc-800 hover:text-zinc-200"
                        }`}
                    >
                        {label}
                    </button>
                );
            })}
        </div>
    );
}

export default function GovtFilterPanel({
    filters,
    patch,
    onReset,
    onClose = null,
    activeCount = 0,
    savedCount = 0,
}) {
    const toggleIn = (key, value) => {
        const cur = filters[key] ?? [];
        patch({
            [key]: cur.includes(value) ? cur.filter((v) => v !== value) : [...cur, value],
        });
    };

    const inputCls =
        "w-full rounded-lg border border-zinc-800 bg-zinc-900 px-2.5 py-1.5 text-xs text-zinc-100 placeholder-zinc-600 outline-none focus:border-zinc-600";

    return (
        <aside
            className={`flex flex-col bg-zinc-900/20 ${
                onClose ? "" : "h-full overflow-y-auto border-r border-zinc-800/80"
            }`}
        >
            <div className="flex items-center justify-between border-b border-zinc-800/80 px-4 py-3">
                <span className="text-sm font-semibold text-zinc-100">
                    Govt Filters
                    {activeCount > 0 && (
                        <span className="ml-1.5 rounded bg-emerald-500/15 px-1.5 py-0.5 text-[10px] font-medium text-emerald-300">
                            {activeCount}
                        </span>
                    )}
                </span>
                <div className="flex items-center gap-2">
                    <button
                        type="button"
                        onClick={onReset}
                        className="text-xs text-zinc-400 hover:text-zinc-200"
                    >
                        Reset
                    </button>
                    {onClose && (
                        <button
                            type="button"
                            onClick={onClose}
                            className="rounded px-2 py-1 text-xs text-zinc-400 hover:bg-zinc-800"
                        >
                            Done
                        </button>
                    )}
                </div>
            </div>

            <Section title="Search">
                <input
                    type="search"
                    value={filters.q}
                    onChange={(e) => patch({ q: e.target.value })}
                    placeholder="Title, org, advt no., branch..."
                    className={inputCls}
                />
            </Section>

            <Section title="Eligibility Status">
                <ChipGroup
                    options={ELIGIBILITY_OPTIONS}
                    selected={filters.eligibility}
                    onToggle={(v) => toggleIn("eligibility", v)}
                />
            </Section>

            <Section title="Government Category">
                <ChipGroup
                    options={CATEGORY_OPTIONS}
                    selected={filters.category}
                    onToggle={(v) => toggleIn("category", v)}
                />
            </Section>

            <Section title="Application Status">
                <ChipGroup
                    options={APP_STATUS_OPTIONS}
                    selected={filters.application_status}
                    onToggle={(v) => toggleIn("application_status", v)}
                />
                <div className="mt-2 flex flex-wrap gap-1.5">
                    {[
                        [null, "All Roles"],
                        [true, "Technical"],
                        [false, "Non-Tech"],
                    ].map(([val, lbl]) => (
                        <button
                            key={lbl}
                            type="button"
                            onClick={() => patch({ technical_only: val })}
                            className={`rounded-md px-2 py-1 text-xs font-medium ring-1 ring-inset ${
                                filters.technical_only === val
                                    ? "bg-zinc-100 text-zinc-900 ring-zinc-100"
                                    : "bg-zinc-900 text-zinc-400 ring-zinc-800 hover:text-zinc-200"
                            }`}
                        >
                            {lbl}
                        </button>
                    ))}
                </div>
            </Section>

            <Section title="Education">
                <ChipGroup
                    options={EDUCATION_OPTIONS}
                    selected={filters.education}
                    onToggle={(v) => toggleIn("education", v)}
                />
            </Section>

            <Section title="Sector">
                <ChipGroup
                    options={SECTOR_OPTIONS}
                    selected={filters.sector}
                    onToggle={(v) => toggleIn("sector", v)}
                />
            </Section>

            <Section title="Additional Criteria">
                <div className="space-y-2">
                    <input
                        type="text"
                        value={filters.location}
                        onChange={(e) => patch({ location: e.target.value })}
                        placeholder="Location (e.g. Andhra Pradesh, Hyderabad)"
                        className={inputCls}
                    />
                    <input
                        type="text"
                        value={filters.organization}
                        onChange={(e) => patch({ organization: e.target.value })}
                        placeholder="Organization (e.g. ISRO, APPSC, SBI)"
                        className={inputCls}
                    />
                    <input
                        type="text"
                        value={filters.branch}
                        onChange={(e) => patch({ branch: e.target.value })}
                        placeholder="Branch (e.g. CSE, IT)"
                        className={inputCls}
                    />
                    <div className="grid grid-cols-2 gap-2">
                        <input
                            type="number"
                            value={filters.salary_min}
                            onChange={(e) => patch({ salary_min: e.target.value })}
                            placeholder="Min salary (₹)"
                            className={inputCls}
                        />
                        <input
                            type="number"
                            value={filters.max_age_limit}
                            onChange={(e) => patch({ max_age_limit: e.target.value })}
                            placeholder="Your age"
                            className={inputCls}
                        />
                    </div>
                    <div className="grid grid-cols-2 gap-2">
                        <input
                            type="number"
                            step="0.5"
                            value={filters.max_experience_years}
                            onChange={(e) => patch({ max_experience_years: e.target.value })}
                            placeholder="Max exp (yrs)"
                            className={inputCls}
                        />
                        <select
                            value={filters.closing_within_days ?? ""}
                            onChange={(e) =>
                                patch({
                                    closing_within_days: e.target.value ? Number(e.target.value) : null,
                                })
                            }
                            className={inputCls}
                        >
                            <option value="">Any deadline</option>
                            <option value="3">Closing in 3d</option>
                            <option value="7">Closing in 7d</option>
                            <option value="15">Closing in 15d</option>
                            <option value="30">Closing in 30d</option>
                        </select>
                    </div>
                </div>
            </Section>

            <Section title="Personal Tracking">
                <label className="flex cursor-pointer items-center gap-2 py-1 text-xs text-zinc-300">
                    <input
                        type="checkbox"
                        checked={filters.saved_only}
                        onChange={(e) => patch({ saved_only: e.target.checked })}
                        className="h-3.5 w-3.5 accent-emerald-500"
                    />
                    Saved only ({savedCount})
                </label>
                <label className="flex cursor-pointer items-center gap-2 py-1 text-xs text-zinc-300">
                    <input
                        type="checkbox"
                        checked={filters.hide_not_interested}
                        onChange={(e) => patch({ hide_not_interested: e.target.checked })}
                        className="h-3.5 w-3.5 accent-emerald-500"
                    />
                    Hide not interested
                </label>
            </Section>
        </aside>
    );
}
