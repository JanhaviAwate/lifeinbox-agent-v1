import { NavLink } from "react-router-dom";
import { useAuth } from "../auth.jsx";

export default function Layout({ children }) {
  const { user, logout } = useAuth();

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">LifeInbox</div>
        <nav>
          <NavLink to="/" end>Dashboard</NavLink>
          <NavLink to="/new">New goal</NavLink>
          <NavLink to="/tasks">Tasks</NavLink>
        </nav>
        <div className="user">
          <span className="muted">{user.full_name || user.email}</span>
          <button className="btn ghost" onClick={logout}>Log out</button>
        </div>
      </header>
      <main className="container">{children}</main>
    </div>
  );
}
