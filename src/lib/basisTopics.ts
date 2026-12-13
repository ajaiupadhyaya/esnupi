/**
 * BASIS topics: the labels the issue index groups and filters by. An issue
 * lists its topics in its meta (`topics: ["ai", "forecasting"]`, one to three).
 * Each topic has one flat colour, used as a filled tag with white text, so
 * every colour here must keep at least 4.5:1 against white (they all clear 5:1).
 * The site blue belongs to AI; the rest come from AJ's palette (rust, olive,
 * signal red, teal, oxblood-plum) plus one violet and ink.
 */
export const BASIS_TOPICS = [
  { id: "ai", label: "AI", color: "#160bff" },
  { id: "compute", label: "Compute", color: "#5b21b6" },
  { id: "film", label: "Film", color: "#b4500c" },
  { id: "forecasting", label: "Forecasting", color: "#22707a" },
  { id: "markets", label: "Markets", color: "#746410" },
  { id: "privacy", label: "Privacy", color: "#111010" },
  { id: "risk", label: "Risk", color: "#bb1124" },
  { id: "valuation", label: "Valuation", color: "#8a2366" },
] as const;

export type BasisTopic = (typeof BASIS_TOPICS)[number];
export type BasisTopicId = BasisTopic["id"];

const BY_ID = new Map<string, BasisTopic>(BASIS_TOPICS.map((t) => [t.id, t]));

export const basisTopic = (id: string): BasisTopic | undefined => BY_ID.get(id);
