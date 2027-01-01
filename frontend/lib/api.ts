export type Suspect = { name: string; path: string; start: number; reasons: string[] };
export type Project = { id: number; name: string; files: number; functions: number; links: number; created: string };
export type Investigation = { id: number; project_id: number; project: string; report: string; suspects: Suspect[]; created: string };
export type Summary = { projects: Project[]; investigations: Investigation[]; hotspots: { project: string; path: string; count: number }[] };

export type Finding = { kind: string; path: string; line: number; message: string; code: string };

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api/v1${path}`, init);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof body.detail === "string" ? body.detail : "The request failed");
  return body as T;
}
