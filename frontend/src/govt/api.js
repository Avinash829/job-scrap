/**
 * API & snapshot loader for the Government Jobs Intelligence Portal.
 */

const BASE = (import.meta.env.VITE_API_BASE ?? "").trim().replace(/\/+$/, "");
const SNAPSHOT_URL = "/govt_jobs.json";
const TRACKING_LS_KEY = "jobscrap.govt.tracking";
const PROFILE_LS_KEY = "jobscrap.govt.profile";

async function apiFetch(path, options = {}, signal) {
    const res = await fetch(`${BASE}/api/v1/govt${path}`, {
        headers: { "Content-Type": "application/json" },
        ...options,
        signal,
    });
    if (!res.ok) {
        throw new Error(`${res.status} ${res.statusText}`);
    }
    return res.json();
}

export async function loadGovtPortalData(signal) {
    // Try live API first when available, fallback to static snapshot for instant Vercel load
    try {
        const [jobsRes, sourcesRes, profileRes, trackingRes] = await Promise.all([
            apiFetch("/jobs?limit=200", {}, signal),
            apiFetch("/sources", {}, signal),
            apiFetch("/profile", {}, signal),
            apiFetch("/tracking", {}, signal),
        ]);
        return {
            vacancies: jobsRes.items ?? [],
            sources: sourcesRes.sources ?? [],
            history: sourcesRes.history ?? [],
            schedule: sourcesRes.schedule ?? { daily_time_ist: "07:00" },
            profile: profileRes,
            tracking: trackingRes ?? {},
            origin: "api",
            generatedAt: null,
        };
    } catch (err) {
        if (err.name === "AbortError") throw err;
    }

    try {
        const res = await fetch(SNAPSHOT_URL, { signal, cache: "no-cache" });
        if (res.ok) {
            const snap = await res.json();
            return {
                vacancies: snap.vacancies ?? [],
                sources: snap.sources ?? [],
                history: [],
                schedule: { daily_time_ist: "07:00" },
                profile: loadLocalProfile(snap.profile),
                tracking: loadLocalTracking(),
                origin: "snapshot",
                generatedAt: snap.generated_at ?? null,
            };
        }
    } catch (err) {
        if (err.name === "AbortError") throw err;
    }

    return {
        vacancies: [],
        sources: [],
        history: [],
        schedule: { daily_time_ist: "07:00" },
        profile: loadLocalProfile(null),
        tracking: loadLocalTracking(),
        origin: "empty",
        generatedAt: null,
    };
}

export function loadLocalTracking() {
    try {
        const raw = localStorage.getItem(TRACKING_LS_KEY);
        return raw ? JSON.parse(raw) : {};
    } catch {
        return {};
    }
}

export function saveLocalTracking(map) {
    try {
        localStorage.setItem(TRACKING_LS_KEY, JSON.stringify(map));
    } catch {
        /* ignore */
    }
}

export function loadLocalProfile(fallback) {
    try {
        const raw = localStorage.getItem(PROFILE_LS_KEY);
        if (raw) return JSON.parse(raw);
    } catch {
        /* ignore */
    }
    return (
        fallback || {
            country: "India",
            domicile_state: "Andhra Pradesh",
            dob: null,
            gender: null,
            category: null,
            completed_qualifications: ["10th", "12th"],
            highest_completed_qualification: "12th",
            current_education: "B.Tech CSE - Final Year",
            graduation_year: 2027,
            engineering_branch: "Computer Science and Engineering",
            experience_years: 0,
            preferred_locations: ["Andhra Pradesh", "All India", "Hyderabad", "Bengaluru", "Remote"],
            preferred_sectors: [
                "it_cs",
                "software",
                "ai_ml",
                "data_science",
                "cybersecurity",
                "engineering",
                "research",
                "banking",
                "administration",
            ],
            interests: [
                "Computer Science",
                "Software Development",
                "IT Officer",
                "Scientist / Engineer",
                "AI / ML",
                "Data Science",
                "Technical Officer",
                "Banking",
                "General Graduate Recruitment",
                "12th Pass Recruitment",
                "Administrative Jobs",
            ],
            excluded_categories: [],
        }
    );
}

export async function updateGovtTracking(vacancyKey, patch) {
    const local = loadLocalTracking();
    const prev = local[vacancyKey] || {
        vacancy_key: vacancyKey,
        saved: false,
        interested: false,
        not_interested: false,
        applied: false,
        not_eligible: false,
        notes: "",
    };
    const merged = { ...prev, ...patch, updated_at: new Date().toISOString() };
    local[vacancyKey] = merged;
    saveLocalTracking(local);

    try {
        return await apiFetch(`/tracking/${encodeURIComponent(vacancyKey)}`, {
            method: "PUT",
            body: JSON.stringify(patch),
        });
    } catch {
        return merged;
    }
}

export async function updateGovtProfile(profile) {
    try {
        localStorage.setItem(PROFILE_LS_KEY, JSON.stringify(profile));
    } catch {
        /* ignore */
    }
    try {
        return await apiFetch("/profile", {
            method: "PUT",
            body: JSON.stringify(profile),
        });
    } catch {
        return profile;
    }
}

export async function triggerGovtScrape(sourceId = null) {
    const qs = sourceId ? `?source_id=${encodeURIComponent(sourceId)}` : "";
    return apiFetch(`/scrape${qs}`, { method: "POST" });
}

export async function getScrapeStatus() {
    return apiFetch("/scrape/status");
}
