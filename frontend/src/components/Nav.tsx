import { NavLink } from "react-router-dom";

const links = [
  { to: "/templates", label: "Templates" },
  { to: "/providers", label: "Providers" },
  { to: "/documents", label: "Documents" },
  { to: "/projects", label: "Projects" },
];

export function Nav() {
  return (
    <nav className="nav">
      <div className="nav-brand">PRD Generator</div>
      <div className="nav-links">
        {links.map((l) => (
          <NavLink key={l.to} to={l.to} className={({ isActive }) => (isActive ? "active" : "")}>
            {l.label}
          </NavLink>
        ))}
      </div>
    </nav>
  );
}
