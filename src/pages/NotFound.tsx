import { Link, useLocation } from "react-router-dom";
import { useNoIndex } from "@/components/seo/SiteSeoHead";
import "./not-found.css";

const PLACES = [
  { to: "/", label: "Home" },
  { to: "/publications", label: "Publications" },
  { to: "/basis", label: "BASIS research notes" },
  { to: "/film", label: "Film photography" },
];

/**
 * Shown for any URL the router doesn't know, and for a BASIS slug that
 * doesn't exist. It used to redirect to "/", which Google counts as a soft
 * 404; this page says so plainly and is marked noindex.
 */
export default function NotFound() {
  const { pathname } = useLocation();
  useNoIndex();

  return (
    <main className="nf-root">
      <p className="nf-cap">404</p>
      <h1 className="nf-title">Nothing here.</h1>
      <p className="nf-body">
        There's no page at <code className="nf-path">{pathname}</code>. It may have moved.
      </p>
      <ul className="nf-links">
        {PLACES.map((p) => (
          <li key={p.to}>
            <Link to={p.to}>{p.label}</Link>
          </li>
        ))}
      </ul>
    </main>
  );
}
