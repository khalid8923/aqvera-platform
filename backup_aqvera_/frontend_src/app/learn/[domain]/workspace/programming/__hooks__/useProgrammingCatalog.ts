import { ProgrammingManifest, ProgrammingTrack } from "./__types__/programming";

/**
 * Fetch Programming domain manifest data from the backend domain API.
 * Returns the manifest with honest coverage status.
 */
export async function fetchProgrammingManifest(): Promise<ProgrammingManifest> {
  const res = await fetch("/api/domains/programming");
  if (!res.ok) {
    throw new Error(`Failed to fetch Programming domain: ${res.status}`);
  }
  const data = await res.json();
  return {
    domain_key: data.key,
    domain_label: data.label,
    domain_slug: data.key,
    description: data.description || "",
    module_version: "1.0.0",
    levels: ["beginner", "intermediate", "advanced"],
    tracks: data.tracks || [],
    feature_ids: [],
    content_available: false,
    is_complete: false,
  };
}

/**
 * Fetch Programming tracks from the backend domain tracks API.
 */
export async function fetchProgrammingTracks(): Promise<ProgrammingTrack[]> {
  const res = await fetch("/api/domains/programming/tracks");
  if (!res.ok) {
    if (res.status === 404) return [];
    throw new Error(`Failed to fetch Programming tracks: ${res.status}`);
  }
  const data = await res.json();
  return (data || []).map((t: any) => ({
    key: t.key,
    label: t.label,
    description: t.description || null,
    difficulty_level: t.difficulty_level || null,
    estimated_hours: t.estimated_hours || null,
  }));
}
