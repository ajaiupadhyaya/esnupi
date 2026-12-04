/**
 * Date formatting shared by BASIS and the Field Guide. Its own module so the
 * guide can use it without importing `basisIssues`, which eagerly globs every
 * issue.
 */
export function formatIssueDate(iso: string) {
  const d = new Date(`${iso}T12:00:00`);
  return Number.isNaN(d.getTime())
    ? iso
    : d.toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" });
}
