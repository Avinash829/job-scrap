/**
 * Government Jobs Intelligence Portal - India (Second Primary Panel).
 * Works cleanly for any public visitor with opt-in personal eligibility filtering.
 */
import { useEffect, useMemo, useRef, useState } from "react";
import GovtFilterPanel from "./GovtFilterPanel.jsx";
import GovtProfileModal from "./GovtProfileModal.jsx";
import GovtSourcesModal from "./GovtSourcesModal.jsx";
import GovtVacancyDetail from "./GovtVacancyDetail.jsx";
import GovtVacancyList from "./GovtVacancyList.jsx";
import {
    loadGovtPortalData,
    triggerGovtScrape,
    updateGovtProfile,
    updateGovtTracking,
} from "./api.js";
import {
    DEFAULT_USER_ELIGIBILITY,
    evaluateVacancyForVisitor,
} from "./eligibility.js";
import {
    DEFAULT_GOVT_FILTERS,
    GOVT_PAGE_SIZE,
    GOVT_SORTS,
    applyGovtFilters,
    computeGovtOverview,
    countGovtActiveFilters,
    sortGovtVacancies,
} from "./filters.js";

const VISITOR_ELIG_KEY = "jobscrap.govt.visitorEligibility";

function loadVisitorElig() {
    try {
        const raw = localStorage.getItem(VISITOR_ELIG_KEY);
        return raw ? { ...DEFAULT_USER_ELIGIBILITY, ...JSON.parse(raw) } : DEFAULT_USER_ELIGIBILITY;
    } catch {
        return DEFAULT_USER_ELIGIBILITY;
    }
}

function Metric({ label, value, tone = "text-zinc-100", onClick }) {
    return (
        <button
            type="button"
            onClick={onClick}
            className="flex min-w-[132px] shrink-0 flex-col rounded-xl border border-zinc-800/80 bg-zinc-900/45 px-3 py-2.5 text-left transition hover:border-zinc-700 hover:bg-zinc-900/80 sm:min-w-0"
        >
            <span className="truncate text-[11px] font-medium text-zinc-400">{label}</span>
            <span className={`mt-1 font-mono text-lg font-semibold leading-none ${tone}`}>{value}</span>
        </button>
    );
}

function GovtSkeleton() {
    return (
        <div className="space-y-2.5" aria-hidden="true">
            {Array.from({ length: 6 }).map((_, i) => (
                <div key={i} className="rounded-2xl border border-zinc-800/80 bg-zinc-900/40 p-4">
                    <div className="h-4 w-3/4 animate-pulse rounded bg-zinc-800" />
                    <div className="mt-2 h-3 w-1/2 animate-pulse rounded bg-zinc-800/70" />
                    <div className="mt-3.5 flex gap-2">
                        <div className="h-5 w-20 animate-pulse rounded-md bg-zinc-800/70" />
                        <div className="h-5 w-24 animate-pulse rounded-md bg-zinc-800/60" />
                    </div>
                </div>
            ))}
        </div>
    );
}

function GovtFilterSheet({ open, onClose, count, children }) {
    useEffect(() => {
        if (!open) return undefined;
        const onKey = (e) => e.key === "Escape" && onClose();
        const previous = document.body.style.overflow;
        document.body.style.overflow = "hidden";
        window.addEventListener("keydown", onKey);
        return () => {
            document.body.style.overflow = previous;
            window.removeEventListener("keydown", onKey);
        };
    }, [open, onClose]);

    if (!open) return null;
    return (
        <div className="fixed inset-0 z-50 md:hidden" role="dialog" aria-modal="true" aria-label="Government Job Filters">
            <button
                type="button"
                aria-label="Close filters"
                onClick={onClose}
                className="absolute inset-0 bg-black/75 backdrop-blur-[1px]"
            />
            <div className="absolute inset-x-0 bottom-0 flex max-h-[92dvh] flex-col overflow-hidden rounded-t-2xl border-t border-zinc-800 bg-zinc-950 shadow-2xl">
                <div className="min-h-0 flex-1 overflow-y-auto">{children}</div>
                <div className="shrink-0 border-t border-zinc-800 p-3 pb-[max(0.75rem,env(safe-area-inset-bottom))]">
                    <button
                        type="button"
                        onClick={onClose}
                        className="w-full rounded-xl bg-emerald-500 py-3 text-sm font-semibold text-zinc-950 active:bg-emerald-400"
                    >
                        Show {count} vacanc{count === 1 ? "y" : "ies"}
                    </button>
                </div>
            </div>
        </div>
    );
}

function GovtPager({ page, pages, onPage }) {
    if (pages <= 1) return null;
    const btn =
        "min-w-10 rounded-lg px-3 py-1.5 text-zinc-300 ring-1 ring-inset ring-zinc-800 disabled:opacity-30 enabled:hover:bg-zinc-800";
    return (
        <div className="flex items-center gap-2 text-xs">
            <button
                type="button"
                aria-label="Previous page"
                disabled={page === 1}
                onClick={() => onPage(page - 1)}
                className={btn}
            >
                ←
            </button>
            <span className="font-mono text-zinc-400">
                {page}/{pages}
            </span>
            <button
                type="button"
                aria-label="Next page"
                disabled={page >= pages}
                onClick={() => onPage(page + 1)}
                className={btn}
            >
                →
            </button>
        </div>
    );
}

export default function GovtPortal() {
    const [filters, setFilters] = useState(DEFAULT_GOVT_FILTERS);
    const [visitorElig, setVisitorElig] = useState(loadVisitorElig);
    const [page, setPage] = useState(1);
    const [data, setData] = useState({
        vacancies: [],
        sources: [],
        schedule: { daily_time_ist: "07:00" },
        profile: null,
        tracking: {},
        origin: "loading",
        generatedAt: null,
    });
    const [loading, setLoading] = useState(true);
    const [selectedVacancy, setSelectedVacancy] = useState(null);
    const [profileOpen, setProfileOpen] = useState(false);
    const [sourcesOpen, setSourcesOpen] = useState(false);
    const [mobileFiltersOpen, setMobileFiltersOpen] = useState(false);
    const mainRef = useRef(null);

    const refresh = () => {
        const ctrl = new AbortController();
        setLoading(true);
        loadGovtPortalData(ctrl.signal)
            .then((res) => setData(res))
            .finally(() => setLoading(false));
        return () => ctrl.abort();
    };

    useEffect(() => refresh(), []);

    const updateVisitorElig = (changes) => {
        setVisitorElig((prev) => {
            const next = { ...prev, ...changes };
            try {
                localStorage.setItem(VISITOR_ELIG_KEY, JSON.stringify(next));
            } catch {
                /* ignore */
            }
            return next;
        });
        setPage(1);
    };

    // Dynamically annotate vacancies against the visitor's own filter settings (if enabled)
    const evaluatedVacancies = useMemo(
        () =>
            data.vacancies.map((v) => ({
                ...v,
                visitor_eligibility: evaluateVacancyForVisitor(v, visitorElig),
            })),
        [data.vacancies, visitorElig]
    );

    const overview = useMemo(
        () => computeGovtOverview(evaluatedVacancies, data.tracking),
        [evaluatedVacancies, data.tracking]
    );

    const visible = useMemo(() => {
        const filtered = applyGovtFilters(evaluatedVacancies, filters, data.tracking);
        return sortGovtVacancies(filtered, filters.order_by);
    }, [evaluatedVacancies, filters, data.tracking]);

    const pages = Math.max(1, Math.ceil(visible.length / GOVT_PAGE_SIZE));
    const current = Math.min(page, pages);
    const items = visible.slice((current - 1) * GOVT_PAGE_SIZE, current * GOVT_PAGE_SIZE);
    const activeCount = countGovtActiveFilters(filters);

    const patch = (changes) => {
        setFilters((f) => ({ ...f, ...changes }));
        setPage(1);
    };

    const goToPage = (next) => {
        setPage(next);
        mainRef.current?.scrollTo({ top: 0, behavior: "smooth" });
    };

    const handleUpdateTracking = async (vacancyKey, trackingPatch) => {
        const updated = await updateGovtTracking(vacancyKey, trackingPatch);
        setData((d) => ({
            ...d,
            tracking: { ...d.tracking, [vacancyKey]: updated },
        }));
    };

    const handleSaveProfile = async (nextProfile) => {
        const saved = await updateGovtProfile(nextProfile);
        setData((d) => ({ ...d, profile: saved }));
        refresh();
    };

    const activeDetail = selectedVacancy
        ? evaluatedVacancies.find((v) => v.vacancy_key === selectedVacancy.vacancy_key) ||
          selectedVacancy
        : null;

    return (
        <div className="grid min-h-0 flex-1 grid-cols-1 md:grid-cols-[268px_1fr] lg:grid-cols-[282px_1fr]">
            <div className="hidden min-h-0 md:block">
                <GovtFilterPanel
                    filters={filters}
                    patch={patch}
                    visitorElig={visitorElig}
                    onUpdateVisitorElig={updateVisitorElig}
                    onReset={() => patch(DEFAULT_GOVT_FILTERS)}
                    activeCount={activeCount}
                    savedCount={overview.saved_jobs}
                />
            </div>

            <GovtFilterSheet
                open={mobileFiltersOpen}
                onClose={() => setMobileFiltersOpen(false)}
                count={visible.length}
            >
                <GovtFilterPanel
                    filters={filters}
                    patch={patch}
                    visitorElig={visitorElig}
                    onUpdateVisitorElig={updateVisitorElig}
                    onReset={() => patch(DEFAULT_GOVT_FILTERS)}
                    onClose={() => setMobileFiltersOpen(false)}
                    activeCount={activeCount}
                    savedCount={overview.saved_jobs}
                />
            </GovtFilterSheet>

            <main ref={mainRef} className="min-h-0 overflow-y-auto px-3.5 pb-24 pt-3 sm:px-5 sm:pb-8 sm:pt-4">
                <div className="mx-auto max-w-5xl">
                    {/* Mobile quick search */}
                    <div className="mb-3 md:hidden">
                        <input
                            type="search"
                            value={filters.q}
                            onChange={(e) => patch({ q: e.target.value })}
                            placeholder="Search govt exam, dept, advt no., branch..."
                            aria-label="Search government vacancies"
                            className="w-full rounded-xl border border-zinc-800 bg-zinc-900/90 px-3.5 py-2.5 text-base text-zinc-100 placeholder-zinc-500 outline-none focus:border-emerald-500/50"
                        />
                    </div>

                    {/* Action & Sort Toolbar */}
                    <div className="mb-3 flex flex-col gap-2.5 sm:flex-row sm:items-center sm:justify-between">
                        <div className="no-scrollbar flex items-center gap-1.5 overflow-x-auto pb-0.5 sm:pb-0">
                            <button
                                type="button"
                                onClick={() => updateVisitorElig({ enabled: !visitorElig.enabled })}
                                className={`shrink-0 whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-medium ring-1 ring-inset transition ${
                                    visitorElig.enabled
                                        ? "bg-emerald-500/15 text-emerald-200 ring-emerald-500/40"
                                        : "bg-zinc-900/80 text-zinc-300 ring-zinc-800 hover:bg-zinc-800"
                                }`}
                            >
                                {visitorElig.enabled
                                    ? "My Eligibility: ON"
                                    : "Check My Eligibility"}
                            </button>
                            <button
                                type="button"
                                onClick={() => setSourcesOpen(true)}
                                className="shrink-0 whitespace-nowrap rounded-lg bg-zinc-900/80 px-3 py-1.5 text-xs font-medium text-zinc-200 ring-1 ring-inset ring-zinc-800 transition hover:bg-zinc-800"
                            >
                                Sources ({data.sources.length || 38})
                            </button>
                            <button
                                type="button"
                                onClick={() => setProfileOpen(true)}
                                className="shrink-0 whitespace-nowrap rounded-lg bg-zinc-900/80 px-2.5 py-1.5 text-xs text-zinc-400 ring-1 ring-inset ring-zinc-800 transition hover:bg-zinc-800 hover:text-zinc-200"
                            >
                                Profile
                            </button>
                            <button
                                type="button"
                                onClick={refresh}
                                className="shrink-0 whitespace-nowrap rounded-lg bg-zinc-900/80 px-2.5 py-1.5 text-xs text-zinc-400 ring-1 ring-inset ring-zinc-800 transition hover:bg-zinc-800 hover:text-zinc-200"
                            >
                                Refresh
                            </button>
                        </div>

                        <div className="no-scrollbar flex items-center gap-1.5 overflow-x-auto pb-0.5 sm:pb-0">
                            {GOVT_SORTS.map(([val, lbl]) => (
                                <button
                                    key={val}
                                    type="button"
                                    onClick={() => patch({ order_by: val })}
                                    className={`shrink-0 whitespace-nowrap rounded-lg px-2.5 py-1.5 text-xs font-medium ring-1 ring-inset transition ${
                                        filters.order_by === val
                                            ? "bg-zinc-100 text-zinc-900 ring-zinc-100"
                                            : "bg-zinc-900/80 text-zinc-400 ring-zinc-800 hover:bg-zinc-800 hover:text-zinc-200"
                                    }`}
                                >
                                    {lbl}
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* Dashboard Overview Metrics */}
                    <div className="no-scrollbar mb-4 flex gap-2 overflow-x-auto pb-1 sm:grid sm:grid-cols-4 sm:overflow-visible sm:pb-0 lg:grid-cols-7">
                    <Metric
                        label="Total Discovered"
                        value={overview.total_discovered}
                        onClick={() => patch(DEFAULT_GOVT_FILTERS)}
                    />
                    <Metric
                        label="New Today"
                        value={overview.new_today}
                        tone="text-emerald-300"
                        onClick={() => patch({ order_by: "recently_discovered" })}
                    />
                    <Metric
                        label="Apps Open"
                        value={overview.applications_open}
                        onClick={() => patch({ application_status: ["open", "closing_soon"] })}
                    />
                    {visitorElig.enabled ? (
                        <>
                            <Metric
                                label="Eligible Now"
                                value={overview.eligible_now}
                                tone="text-emerald-400"
                                onClick={() => patch({ eligibility: ["eligible_now"] })}
                            />
                            <Metric
                                label="Potentially Eligible"
                                value={overview.potentially_eligible}
                                tone="text-sky-300"
                                onClick={() => patch({ eligibility: ["potentially_eligible"] })}
                            />
                        </>
                    ) : (
                        <>
                            <Metric
                                label="Technical / Engg"
                                value={overview.technical}
                                tone="text-sky-300"
                                onClick={() => patch({ technical_only: true })}
                            />
                            <Metric
                                label="10th / 12th / Diploma"
                                value={overview.entry_12th_diploma}
                                tone="text-violet-300"
                                onClick={() => patch({ education: ["10th", "12th", "diploma"] })}
                            />
                        </>
                    )}
                    <Metric
                        label="Closing Soon"
                        value={overview.closing_soon}
                        tone="text-red-300"
                        onClick={() => patch({ application_status: ["closing_soon"] })}
                    />
                    <Metric
                        label="Saved Jobs"
                        value={overview.saved_jobs}
                        tone="text-amber-300"
                        onClick={() => patch({ saved_only: !filters.saved_only })}
                    />
                </div>

                <div className="mb-3 flex items-center justify-between gap-3 text-xs text-zinc-500">
                    <span>
                        {loading
                            ? "Loading government vacancies..."
                            : `${visible.length} of ${overview.total_discovered} vacancies`}
                    </span>
                    <GovtPager page={current} pages={pages} onPage={goToPage} />
                </div>

                {loading ? (
                    <GovtSkeleton />
                ) : items.length === 0 ? (
                    <div className="rounded-2xl border border-zinc-800 bg-zinc-900/30 p-8 text-center">
                        <p className="text-sm font-medium text-zinc-200">
                            No government vacancies match these filters.
                        </p>
                        <p className="mx-auto mt-1 max-w-xs text-xs text-zinc-500">
                            Reset filters or inspect Sources to trigger a portal scan.
                        </p>
                        <button
                            type="button"
                            onClick={() => patch(DEFAULT_GOVT_FILTERS)}
                            className="mt-4 rounded-lg bg-zinc-800 px-3.5 py-2 text-xs font-medium text-zinc-100 hover:bg-zinc-700"
                        >
                            Reset filters
                        </button>
                    </div>
                ) : (
                    <>
                        <GovtVacancyList
                            vacancies={items}
                            tracking={data.tracking}
                            selectedKey={selectedVacancy?.vacancy_key}
                            onSelect={(v) => setSelectedVacancy(v)}
                            onToggleSave={(v) => {
                                const cur = data.tracking[v.vacancy_key]?.saved ?? false;
                                handleUpdateTracking(v.vacancy_key, { saved: !cur });
                            }}
                        />
                        {pages > 1 && (
                            <div className="mt-5 flex justify-center">
                                <GovtPager page={current} pages={pages} onPage={goToPage} />
                            </div>
                        )}
                    </>
                )}
                </div>
            </main>

            {/* Mobile Floating Filters CTA */}
            <button
                type="button"
                onClick={() => setMobileFiltersOpen(true)}
                className="fixed bottom-[max(1rem,env(safe-area-inset-bottom))] right-4 z-40 flex items-center gap-2 rounded-full bg-zinc-100 px-4 py-3 text-sm font-semibold text-zinc-900 shadow-xl shadow-black/50 active:bg-white md:hidden"
            >
                <svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true" className="h-4 w-4">
                    <path d="M3 5a1 1 0 0 1 1-1h12a1 1 0 0 1 .8 1.6L12 11.93V16a1 1 0 0 1-1.45.9l-2-1A1 1 0 0 1 8 15v-3.07L3.2 5.6A1 1 0 0 1 3 5Z" />
                </svg>
                Filters
                {activeCount > 0 && (
                    <span className="rounded-full bg-emerald-500 px-2 py-0.5 text-[11px] font-bold text-zinc-950">
                        {activeCount}
                    </span>
                )}
            </button>

            {activeDetail && (
                <GovtVacancyDetail
                    vacancy={activeDetail}
                    tracking={data.tracking[activeDetail.vacancy_key]}
                    visitorEligEnabled={visitorElig.enabled}
                    onEnableVisitorElig={() => updateVisitorElig({ enabled: true })}
                    onClose={() => setSelectedVacancy(null)}
                    onUpdateTracking={handleUpdateTracking}
                />
            )}

            {profileOpen && data.profile && (
                <GovtProfileModal
                    profile={data.profile}
                    onSave={handleSaveProfile}
                    onClose={() => setProfileOpen(false)}
                />
            )}

            {sourcesOpen && (
                <GovtSourcesModal
                    sources={data.sources}
                    schedule={data.schedule}
                    origin={data.origin}
                    onTriggerScrape={triggerGovtScrape}
                    onClose={() => setSourcesOpen(false)}
                />
            )}
        </div>
    );
}
