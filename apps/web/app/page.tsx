"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";

type User = { role: "tenant" | "manager" | "owner" | "admin"; name: string; email: string; organization_id: string | null; message: string };
type Tokens = { access_token: string; refresh_token: string };
type Bed = { id: string; label: string; status: string };
type Room = { id: string; property_id: string; label: string; floor: string; sharing: number; monthly_rent: number; beds: Bed[] };
type Tenant = { id: string; property_id: string; bed_id: string; full_name: string; email: string; phone: string; move_in: string; monthly_rent: number; room: string };
type Invoice = { id: string; tenant_id: string; period: string; rent: number; status: string; due_date: string; tenant: string };
type Complaint = { id: string; tenant_id: string; title: string; description: string; category: string; status: string; tenant: string };
type Property = { id: string; name: string; address: string };
type Overview = { properties: Property[]; rooms: Room[]; tenants: Tenant[]; invoices: Invoice[]; complaints: Complaint[] };

const API = "/api/v1";
const empty: Overview = { properties: [], rooms: [], tenants: [], invoices: [], complaints: [] };
const money = (amount: number) => new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(amount);
const SESSION_EXPIRED = "Your session has expired. Sign in again.";
const localDateInput = () => {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, "0");
  const day = String(now.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
};
const localMonthInput = () => localDateInput().slice(0, 7);

async function responseData(response: Response): Promise<Record<string, unknown>> {
  const payload: unknown = await response.json().catch(() => ({}));
  return payload && typeof payload === "object" ? payload as Record<string, unknown> : {};
}

function responseMessage(payload: Record<string, unknown>, fallback: string): string {
  const error = payload.error;
  if (error && typeof error === "object" && "message" in error && typeof error.message === "string") {
    return error.message;
  }
  return typeof payload.detail === "string" ? payload.detail : fallback;
}

function connectionMessage(): string {
  return "StayWize could not reach its API. Check that the API is running and that API_PROXY_TARGET points to it.";
}

export default function Home() {
  const [credentials, setCredentials] = useState({ email: "", password: "" });
  const [isRestoring, setIsRestoring] = useState(true);
  const [tokens, setTokens] = useState<Tokens | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [data, setData] = useState<Overview>(empty);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [section, setSection] = useState("Overview");
  const [show, setShow] = useState("");
  const [complaintTenantId, setComplaintTenantId] = useState("");

  useEffect(() => {
    try {
      const stored = sessionStorage.getItem("staywize.tokens");
      if (stored) {
        const parsed: unknown = JSON.parse(stored);
        if (parsed && typeof parsed === "object" && "access_token" in parsed && "refresh_token" in parsed && typeof parsed.access_token === "string" && typeof parsed.refresh_token === "string") {
          setTokens(parsed as Tokens);
        } else {
          sessionStorage.removeItem("staywize.tokens");
        }
      }
    } catch {
      try { sessionStorage.removeItem("staywize.tokens"); } catch { /* Storage can be disabled by browser policy. */ }
    } finally {
      setIsRestoring(false);
    }
  }, []);

  const load = useCallback(async (accessToken: string, signal?: AbortSignal) => {
    const headers = { Authorization: `Bearer ${accessToken}` };
    const [who, overview] = await Promise.all([
      fetch(`${API}/dashboard/me`, { headers, signal }),
      fetch(`${API}/property/overview`, { headers, signal }),
    ]);
    if (!who.ok) {
      const payload = await responseData(who);
      throw new Error(who.status === 401 ? SESSION_EXPIRED : responseMessage(payload, who.status >= 500 ? connectionMessage() : "Could not load your account."));
    }
    if (!overview.ok) {
      const payload = await responseData(overview);
      throw new Error(responseMessage(payload, overview.status >= 500 ? connectionMessage() : "Could not load your StayWize workspace."));
    }
    const [userResult, overviewResult] = await Promise.all([who.json(), overview.json()]);
    if (signal?.aborted) return;
    setUser(userResult as User);
    setData(overviewResult as Overview);
  }, []);

  useEffect(() => {
    if (!tokens) return;
    const controller = new AbortController();
    load(tokens.access_token, controller.signal).catch((reason: unknown) => {
      if (controller.signal.aborted) return;
      const message = reason instanceof TypeError ? connectionMessage() : reason instanceof Error ? reason.message : "Could not load your StayWize workspace.";
      setError(message);
      if (message === SESSION_EXPIRED) {
        setTokens(null);
        sessionStorage.removeItem("staywize.tokens");
      }
    });
    return () => controller.abort();
  }, [tokens, load]);

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      const response = await fetch(`${API}/auth/login`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(credentials) });
      const result = await responseData(response);
      if (!response.ok) throw new Error(responseMessage(result, response.status >= 500 ? connectionMessage() : "Unable to sign in"));
      try { sessionStorage.setItem("staywize.tokens", JSON.stringify(result)); } catch { /* Keep the current session even when persistence is unavailable. */ }
      setTokens(result as Tokens);
    } catch (reason) { setError(reason instanceof TypeError ? connectionMessage() : reason instanceof Error ? reason.message : "Unable to sign in"); }
    finally { setBusy(false); }
  }

  async function registerAccount(details: { full_name: string; organization_name: string; email: string; password: string }): Promise<boolean> {
    setBusy(true); setError(""); setNotice("");
    try {
      const response = await fetch(`${API}/auth/register`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(details) });
      const result = await responseData(response);
      if (!response.ok) throw new Error(responseMessage(result, response.status >= 500 ? connectionMessage() : "Unable to register"));
      setCredentials({ email: details.email, password: "" });
      setNotice("Registration complete. Sign in with the email and password you just created.");
      return true;
    } catch (reason) { setError(reason instanceof TypeError ? connectionMessage() : reason instanceof Error ? reason.message : "Unable to register"); return false; }
    finally { setBusy(false); }
  }

  async function signOut() {
    if (tokens) await fetch(`${API}/auth/logout`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token: tokens.refresh_token }) }).catch(() => undefined);
    try { sessionStorage.removeItem("staywize.tokens"); } catch { /* Session state can still be cleared in memory. */ }
    setTokens(null); setUser(null); setData(empty);
  }

  async function mutate(path: string, body: object, success: string) {
    if (!tokens) return;
    setError(""); setNotice(""); setBusy(true);
    try {
      const response = await fetch(`${API}${path}`, { method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${tokens.access_token}` }, body: JSON.stringify(body) });
      const result = await responseData(response);
      if (!response.ok) throw new Error(responseMessage(result, response.status >= 500 ? connectionMessage() : "Unable to complete this action"));
      await load(tokens.access_token); setNotice(success); setShow("");
    } catch (reason) { setError(reason instanceof TypeError ? connectionMessage() : reason instanceof Error ? reason.message : "Unable to complete this action"); }
    finally { setBusy(false); }
  }

  async function updateComplaint(id: string, status: string) {
    if (!tokens) return;
    setBusy(true); setError(""); setNotice("");
    try {
      const response = await fetch(`${API}/property/complaints/${id}?status=${encodeURIComponent(status)}`, { method: "PATCH", headers: { Authorization: `Bearer ${tokens.access_token}` } });
      const result = await responseData(response);
      if (!response.ok) throw new Error(responseMessage(result, response.status >= 500 ? connectionMessage() : "Could not update the complaint."));
      await load(tokens.access_token);
      setNotice("Complaint status updated.");
    } catch (reason) { setError(reason instanceof TypeError ? connectionMessage() : reason instanceof Error ? reason.message : "Could not update the complaint."); }
    finally { setBusy(false); }
  }

  async function checkoutTenant(id: string) {
    if (!tokens || !window.confirm("Check out this resident and release their bed?")) return;
    setBusy(true); setError(""); setNotice("");
    try {
      const response = await fetch(`${API}/property/tenants/${id}/checkout`, { method: "POST", headers: { Authorization: `Bearer ${tokens.access_token}` } });
      const result = await responseData(response);
      if (!response.ok) throw new Error(responseMessage(result, response.status >= 500 ? connectionMessage() : "Could not check out this resident."));
      await load(tokens.access_token);
      setNotice("Resident checked out and bed released.");
    } catch (reason) { setError(reason instanceof TypeError ? connectionMessage() : reason instanceof Error ? reason.message : "Could not check out this resident."); }
    finally { setBusy(false); }
  }

  if (isRestoring || (tokens && !user && !error)) return <AuthLoading />;
  if (!user) return <Login credentials={credentials} setCredentials={setCredentials} onSubmit={signIn} onRegister={registerAccount} busy={busy} error={error} notice={notice} />;
  const canManage = user.role === "manager" || user.role === "owner" || user.role === "admin";
  const occupied = data.rooms.reduce((sum, room) => sum + room.beds.filter((bed) => bed.status === "occupied").length, 0);
  const totalBeds = data.rooms.reduce((sum, room) => sum + room.beds.length, 0);
  const outstanding = data.invoices.filter((invoice) => invoice.status === "due").reduce((sum, invoice) => sum + invoice.rent, 0);
  const openComplaints = data.complaints.filter((item) => !["resolved", "closed"].includes(item.status)).length;

  const nav = ["Overview", "Rooms & beds", "Residents", "Rent", "Complaints"];
  return <main className="min-h-screen bg-[#f5f7f8] text-slate-900 lg:flex">
    <aside className="flex shrink-0 flex-col bg-[#102c2b] p-5 text-white lg:min-h-screen lg:w-[250px] lg:p-6">
      <a className="flex items-center gap-3 text-lg font-bold" href="#overview"><span className="grid h-9 w-9 place-items-center rounded-xl bg-teal-300 text-[#102c2b]">S</span>staywize<span className="-ml-3 text-teal-300">.</span></a>
      <p className="mb-3 mt-11 text-[10px] font-bold uppercase tracking-[.2em] text-teal-100/50">Workspace</p>
      <nav className="space-y-1" aria-label="Main navigation">{nav.map((item, index) => <button key={item} onClick={() => setSection(item)} className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-sm transition ${section === item ? "bg-white/10 text-white" : "text-teal-50/65 hover:bg-white/5 hover:text-white"}`}><span className="w-5 text-center text-base">{["⌂", "▦", "♙", "₹", "◇"][index]}</span>{item}{item === "Complaints" && openComplaints > 0 && <span className="ml-auto rounded-full bg-amber-300 px-2 py-0.5 text-[10px] font-bold text-slate-900">{openComplaints}</span>}</button>)}</nav>
      <div className="mt-auto hidden rounded-2xl border border-white/10 bg-white/5 p-4 lg:block"><p className="text-xs font-semibold">StayWize AI</p><p className="mt-1 text-[11px] leading-5 text-teal-50/55">One calm place to run your accommodation.</p></div>
      <button onClick={signOut} className="mt-8 flex items-center gap-3 rounded-xl px-3 py-3 text-left text-sm text-teal-50/65 hover:bg-white/5 hover:text-white">↪ <span>Sign out</span></button>
    </aside>
    <section className="min-w-0 flex-1 px-5 py-6 md:px-9 md:py-8">
      <header className="flex flex-wrap items-center justify-between gap-4"><div><p className="text-xs font-medium text-slate-500">{data.properties[0]?.name ?? "Your property workspace"}</p><h1 className="mt-1 text-2xl font-semibold tracking-tight">{section === "Overview" ? `Good to see you, ${user.name.split(" ")[0]}` : section}</h1></div><div className="flex items-center gap-3"><span className="hidden rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-medium capitalize text-emerald-800 sm:inline-flex">{user.role} workspace</span><span className="grid h-10 w-10 place-items-center rounded-full bg-[#d9ece6] text-sm font-bold text-[#176a58]">{user.name.split(" ").map((n) => n[0]).slice(0, 2).join("").toUpperCase()}</span></div></header>
      {error && <p role="alert" className="mt-5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">{error}</p>}
      {notice && <p role="status" className="mt-5 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{notice}</p>}
      {!canManage ? <TenantView user={user} data={data} onComplaint={(tenantId) => { setComplaintTenantId(tenantId); setShow("complaint"); }} /> : <>
        {section === "Overview" && <>
          <div className="mt-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Metric label="Monthly rent due" value={money(outstanding)} note={`${data.invoices.filter((i) => i.status === "due").length} invoices outstanding`} icon="₹" tone="mint" />
            <Metric label="Bed occupancy" value={totalBeds ? `${Math.round(occupied / totalBeds * 100)}%` : "—"} note={`${occupied} occupied · ${totalBeds - occupied} available`} icon="▦" tone="blue" />
            <Metric label="Active residents" value={String(data.tenants.length)} note="Across your properties" icon="♙" tone="purple" />
            <Metric label="Open complaints" value={String(openComplaints)} note="Needs attention" icon="◇" tone="amber" />
          </div>
          <div className="mt-6 grid gap-5 xl:grid-cols-[1.35fr_.9fr]">
            <Panel title="Room availability" subtitle="A quick look at your rooms and bed status" action={canManage && <button onClick={() => setShow("room")} className="text-xs font-semibold text-teal-800 hover:text-teal-950">+ Add room</button>}>
              {data.rooms.length ? <div className="space-y-3">{data.rooms.slice(0, 6).map((room) => <RoomRow key={room.id} room={room} />)}</div> : <Empty title="No rooms yet" text="Create a property, then add its first room." action={<button onClick={() => setShow("property")} className="btn-primary">Add property</button>} />}
            </Panel>
            <Panel title="Recent complaints" subtitle="Track resident requests" action={<button onClick={() => setSection("Complaints")} className="text-xs font-semibold text-teal-800">View all</button>}>
              {data.complaints.length ? <div className="space-y-4">{data.complaints.slice(0, 4).map((item) => <div key={item.id} className="flex items-start gap-3 border-b border-slate-100 pb-4 last:border-0"><span className="mt-1 grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-amber-50 text-amber-700">◇</span><div className="min-w-0 flex-1"><p className="truncate text-sm font-semibold">{item.title}</p><p className="mt-1 text-xs text-slate-500">{item.tenant} · {item.category}</p></div><Status value={item.status} /></div>)}</div> : <Empty title="All quiet here" text="Resident complaints will show up here." />}
            </Panel>
          </div>
          <div className="mt-5"><Panel title="Rent collection" subtitle="Latest invoices across your properties" action={<button onClick={() => setShow("invoice")} className="text-xs font-semibold text-teal-800">Generate invoices</button>}>{data.invoices.length ? <InvoiceTable invoices={data.invoices.slice(0, 5)} /> : <Empty title="No invoices generated" text="Generate this month’s rent invoices for your active residents." action={<button onClick={() => setShow("invoice")} className="btn-primary">Generate invoices</button>} />}</Panel></div>
        </>}
        {section === "Rooms & beds" && <Panel title="Rooms & beds" subtitle="Manage inventory and availability" action={<button onClick={() => setShow(data.properties.length ? "room" : "property")} className="btn-primary">+ Add {data.properties.length ? "room" : "property"}</button>}>{data.rooms.length ? <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">{data.rooms.map((room) => <RoomCard key={room.id} room={room} />)}</div> : <Empty title="Start with your property" text="Add a property, then create rooms and beds for resident allocation." action={<button onClick={() => setShow("property")} className="btn-primary">Add property</button>} />}</Panel>}
        {section === "Residents" && <Panel title="Residents" subtitle={`${data.tenants.length} active residents`} action={<button onClick={() => setShow("tenant")} className="btn-primary" disabled={!data.rooms.length}>+ Onboard resident</button>}>{data.tenants.length ? <TenantTable tenants={data.tenants} onCheckout={checkoutTenant} /> : <Empty title="No residents yet" text="Onboard a resident and assign them to an available bed." action={data.rooms.length > 0 && <button onClick={() => setShow("tenant")} className="btn-primary">Onboard resident</button>} />}</Panel>}
        {section === "Rent" && <Panel title="Rent invoices" subtitle="Monthly rent collection" action={<button onClick={() => setShow("invoice")} className="btn-primary" disabled={!data.tenants.length}>Generate invoices</button>}>{data.invoices.length ? <InvoiceTable invoices={data.invoices} /> : <Empty title="No invoices yet" text="Generate invoices to track monthly rent due." />}</Panel>}
        {section === "Complaints" && <Panel title="Resident complaints" subtitle={`${openComplaints} requests need attention`}>{data.complaints.length ? <div className="divide-y divide-slate-100">{data.complaints.map((item) => <div key={item.id} className="flex flex-wrap items-center gap-4 py-4"><div className="min-w-0 flex-1"><p className="font-semibold">{item.title}</p><p className="mt-1 text-sm text-slate-500">{item.description}</p><p className="mt-1 text-xs text-slate-400">{item.tenant} · {item.category}</p></div><Status value={item.status} /><select aria-label={`Update ${item.title} status`} value={item.status} onChange={(event) => updateComplaint(item.id, event.target.value)} className="field w-auto"><option value="open">Open</option><option value="in_progress">In progress</option><option value="resolved">Resolved</option><option value="closed">Closed</option></select></div>)}</div> : <Empty title="No complaints" text="Resident requests will appear here when submitted." />}</Panel>}
      </>}
    </section>
    {show && <Modal title={{ property: "Add property", room: "Add a room", tenant: "Onboard resident", invoice: "Generate rent invoices", complaint: "Raise a complaint" }[show] ?? "Action"} onClose={() => setShow("")}>
      {show === "property" && <PropertyForm busy={busy} onSave={(body) => mutate("/property/properties", body, "Property created. Add rooms to set up beds.")} />}
      {show === "room" && <RoomForm properties={data.properties} busy={busy} onSave={(body) => mutate("/property/rooms", body, "Room and beds added to your inventory.")} />}
      {show === "tenant" && <TenantForm data={data} busy={busy} onSave={(body) => mutate("/property/tenants", body, "Resident onboarded and bed allocated.")} />}
      {show === "invoice" && <InvoiceForm busy={busy} onSave={(body) => mutate("/property/invoices/generate", body, "Monthly invoices generated.")} />}
      {show === "complaint" && <ComplaintForm data={data} initialTenant={complaintTenantId} busy={busy} onSave={(body) => mutate("/property/complaints", body, "Complaint submitted.")} />}
    </Modal>}
  </main>;
}

function AuthLoading() {
  return <main className="grid min-h-screen place-items-center bg-[#f4f7f5] text-sm text-slate-600" aria-live="polite">
    <div className="flex items-center gap-3 rounded-2xl bg-white px-6 py-5 shadow-sm">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-teal-700 border-t-transparent" aria-hidden="true" />
      <span>Loading your StayWize workspace…</span>
    </div>
  </main>;
}

function Login({ credentials, setCredentials, onSubmit, onRegister, busy, error, notice }: { credentials: { email: string; password: string }; setCredentials: (v: { email: string; password: string }) => void; onSubmit: (e: FormEvent<HTMLFormElement>) => void; onRegister: (v: { full_name: string; organization_name: string; email: string; password: string }) => Promise<boolean>; busy: boolean; error: string; notice: string }) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [fullName, setFullName] = useState("");
  const [organization, setOrganization] = useState("");
  return <main className="grid min-h-screen place-items-center bg-[#f4f7f5] px-5 py-12"><section className="w-full max-w-5xl overflow-hidden rounded-[28px] bg-white shadow-xl shadow-slate-200/60 md:grid md:grid-cols-[1.08fr_.92fr]">
    <div className="flex min-h-[500px] flex-col justify-between bg-[#102c2b] p-9 text-white md:p-14"><a className="flex items-center gap-3 text-lg font-bold" href="#home"><span className="grid h-9 w-9 place-items-center rounded-xl bg-teal-300 text-[#102c2b]">S</span>staywize<span className="-ml-3 text-teal-300">.</span></a><div className="my-14"><p className="mb-4 text-xs font-bold uppercase tracking-[.24em] text-teal-300">Intelligent PG & Hostel Management</p><h1 className="max-w-md text-4xl font-semibold leading-tight tracking-tight md:text-5xl">Your stay, managed with clarity.</h1><p className="mt-5 max-w-sm text-sm leading-6 text-teal-50/65">One calm place for accommodation teams and residents to stay in sync.</p><div className="mt-10 flex gap-2"><span className="h-1.5 w-8 rounded-full bg-teal-300"/><span className="h-1.5 w-3 rounded-full bg-white/25"/><span className="h-1.5 w-3 rounded-full bg-white/25"/></div></div><p className="text-xs text-teal-50/45">A connected home for every StayWize community.</p></div>
    <div className="p-8 md:p-14"><p className="text-sm font-semibold text-teal-800">{mode === "login" ? "Welcome back" : "Get started"}</p><h2 className="mt-2 text-2xl font-semibold">{mode === "login" ? "Sign in to StayWize" : "Create your StayWize account"}</h2><p className="mt-2 text-sm text-slate-500">{mode === "login" ? "Sign in with the email and password you registered." : "Enter your details to set up your account and property workspace."}</p><form className="mt-8 space-y-5" onSubmit={(event) => { if (mode === "login") onSubmit(event); else { event.preventDefault(); onRegister({ full_name: fullName, organization_name: organization, email: credentials.email, password: credentials.password }).then((success) => { if (success) setMode("login"); }); } }}>{mode === "register" && <><label className="block text-sm font-medium">Your name<input required minLength={2} maxLength={160} autoComplete="name" value={fullName} onChange={(e) => setFullName(e.target.value)} className="field mt-2 w-full" placeholder="Your full name" /></label><label className="block text-sm font-medium">Organization or property name<input required minLength={2} maxLength={160} value={organization} onChange={(e) => setOrganization(e.target.value)} className="field mt-2 w-full" placeholder="e.g. Green Nest Residency" /></label></>}<label className="block text-sm font-medium">Username (email)<input autoComplete="username" required type="email" value={credentials.email} onChange={(e) => setCredentials({ ...credentials, email: e.target.value })} className="field mt-2 w-full" placeholder="you@example.com" /></label><label className="block text-sm font-medium">Password<input autoComplete={mode === "login" ? "current-password" : "new-password"} required minLength={8} type="password" value={credentials.password} onChange={(e) => setCredentials({ ...credentials, password: e.target.value })} className="field mt-2 w-full" placeholder={mode === "login" ? "Enter your password" : "Create a password (8+ characters)"} /></label>{error && <p role="alert" className="rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</p>}{notice && mode === "login" && <p role="status" className="rounded-lg bg-emerald-50 px-3 py-2 text-sm text-emerald-800">{notice}</p>}<button disabled={busy} className="btn-primary w-full justify-center py-3">{busy ? (mode === "login" ? "Signing in…" : "Creating account…") : (mode === "login" ? "Sign in" : "Register") }<span>→</span></button></form><button type="button" onClick={() => { setMode(mode === "login" ? "register" : "login"); }} className="mt-5 w-full text-center text-sm font-medium text-teal-800 hover:underline">{mode === "login" ? "New to StayWize? Create an account" : "Already registered? Sign in"}</button><p className="mt-6 text-center text-xs text-slate-400">Secure access for your StayWize account</p></div>
  </section></main>;
}

function Metric({ label, value, note, icon, tone }: { label: string; value: string; note: string; icon: string; tone: string }) {
  const tones: Record<string, string> = { mint: "bg-emerald-50 text-emerald-700", blue: "bg-blue-50 text-blue-700", purple: "bg-violet-50 text-violet-700", amber: "bg-amber-50 text-amber-700" };
  return <div className="rounded-2xl border border-slate-200/80 bg-white p-5"><div className="flex items-center justify-between"><p className="text-xs font-medium text-slate-500">{label}</p><span className={`grid h-9 w-9 place-items-center rounded-xl text-base font-semibold ${tones[tone]}`}>{icon}</span></div><p className="mt-4 text-[26px] font-semibold tracking-tight">{value}</p><p className="mt-1 text-xs text-slate-500">{note}</p></div>;
}
function Panel({ title, subtitle, action, children }: { title: string; subtitle?: string; action?: React.ReactNode; children: React.ReactNode }) { return <section className="rounded-2xl border border-slate-200/80 bg-white p-5 md:p-6"><div className="mb-5 flex items-start justify-between gap-3"><div><h2 className="font-semibold">{title}</h2>{subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}</div>{action}</div>{children}</section>; }
function Empty({ title, text, action }: { title: string; text: string; action?: React.ReactNode }) { return <div className="grid min-h-40 place-items-center rounded-xl border border-dashed border-slate-200 px-5 py-8 text-center"><div><span className="mx-auto grid h-10 w-10 place-items-center rounded-xl bg-slate-50 text-slate-500">⌂</span><p className="mt-3 text-sm font-semibold">{title}</p><p className="mx-auto mt-1 max-w-xs text-xs leading-5 text-slate-500">{text}</p>{action && <div className="mt-4">{action}</div>}</div></div>; }
function RoomRow({ room }: { room: Room }) { const used = room.beds.filter((b) => b.status === "occupied").length; return <div className="flex items-center gap-3 rounded-xl border border-slate-100 p-3"><span className="grid h-10 w-10 place-items-center rounded-xl bg-teal-50 text-teal-800">▦</span><div className="min-w-0 flex-1"><p className="text-sm font-semibold">Room {room.label}</p><p className="mt-1 text-xs text-slate-500">{room.floor} · {used}/{room.beds.length} beds occupied</p></div><div className="flex gap-1">{room.beds.map((bed) => <span key={bed.id} title={`${bed.label}: ${bed.status}`} className={`h-2.5 w-2.5 rounded-full ${bed.status === "occupied" ? "bg-teal-600" : "bg-slate-200"}`} />)}</div></div>; }
function RoomCard({ room }: { room: Room }) { return <div className="rounded-xl border border-slate-200 p-4"><div className="flex justify-between"><div><p className="font-semibold">Room {room.label}</p><p className="mt-1 text-xs text-slate-500">{room.floor} · {money(room.monthly_rent)}/month</p></div><span className="text-xs text-slate-500">{room.sharing} sharing</span></div><div className="mt-4 grid grid-cols-4 gap-2">{room.beds.map((bed) => <div key={bed.id} className={`rounded-lg border p-2 text-center ${bed.status === "occupied" ? "border-teal-100 bg-teal-50" : "border-slate-100 bg-slate-50"}`}><span className={`mx-auto grid h-7 w-7 place-items-center rounded-lg text-xs ${bed.status === "occupied" ? "bg-teal-700 text-white" : "bg-white text-slate-500"}`}>{bed.status === "occupied" ? "✓" : "—"}</span><p className="mt-1 truncate text-[10px] text-slate-500">{bed.label}</p></div>)}</div></div>; }
function Status({ value }: { value: string }) { const style = value === "due" || value === "open" ? "bg-amber-50 text-amber-700" : value === "in_progress" ? "bg-blue-50 text-blue-700" : value === "resolved" || value === "closed" ? "bg-emerald-50 text-emerald-700" : "bg-slate-100 text-slate-600"; return <span className={`rounded-full px-2.5 py-1 text-[10px] font-semibold capitalize ${style}`}>{value.replace("_", " ")}</span>; }
function TenantTable({ tenants, onCheckout }: { tenants: Tenant[]; onCheckout: (id: string) => void }) { return <div className="overflow-x-auto"><table className="w-full min-w-[700px] text-left text-sm"><thead className="text-xs text-slate-500"><tr><th className="pb-3 font-medium">Resident</th><th className="pb-3 font-medium">Room</th><th className="pb-3 font-medium">Move-in</th><th className="pb-3 font-medium">Monthly rent</th><th className="pb-3 font-medium">Action</th></tr></thead><tbody>{tenants.map((t) => <tr key={t.id} className="border-t border-slate-100"><td className="py-3"><p className="font-medium">{t.full_name}</p><p className="text-xs text-slate-500">{t.email}</p></td><td>{t.room}</td><td>{t.move_in}</td><td>{money(t.monthly_rent)}</td><td><button onClick={() => onCheckout(t.id)} className="text-xs font-semibold text-rose-700 hover:underline">Check out</button></td></tr>)}</tbody></table></div>; }
function InvoiceTable({ invoices }: { invoices: Invoice[] }) { return <div className="overflow-x-auto"><table className="w-full min-w-[580px] text-left text-sm"><thead className="text-xs text-slate-500"><tr><th className="pb-3 font-medium">Resident</th><th className="pb-3 font-medium">Period</th><th className="pb-3 font-medium">Due date</th><th className="pb-3 font-medium">Amount</th><th className="pb-3 font-medium">Status</th></tr></thead><tbody>{invoices.map((i) => <tr key={i.id} className="border-t border-slate-100"><td className="py-3 font-medium">{i.tenant}</td><td>{i.period}</td><td>{i.due_date}</td><td>{money(i.rent)}</td><td><Status value={i.status} /></td></tr>)}</tbody></table></div>; }
function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: React.ReactNode }) { return <div className="fixed inset-0 z-20 grid place-items-center bg-slate-950/40 p-4" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}><section role="dialog" aria-modal="true" aria-label={title} className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl bg-white p-6 shadow-2xl"><div className="mb-5 flex items-center justify-between"><h2 className="text-lg font-semibold">{title}</h2><button onClick={onClose} aria-label="Close" className="grid h-8 w-8 place-items-center rounded-lg text-slate-500 hover:bg-slate-100">×</button></div>{children}</section></div>; }
function FormFrame({ busy, onSubmit, children, button }: { busy: boolean; onSubmit: (e: FormEvent<HTMLFormElement>) => void; children: React.ReactNode; button: string }) { return <form onSubmit={onSubmit} className="space-y-4">{children}<button disabled={busy} className="btn-primary mt-2 w-full justify-center">{busy ? "Saving…" : button}</button></form>; }
function PropertyForm({ busy, onSave }: { busy: boolean; onSave: (v: object) => void }) { const [name, setName] = useState(""); const [address, setAddress] = useState(""); return <FormFrame busy={busy} button="Create property" onSubmit={(e) => { e.preventDefault(); onSave({ name, address }); }}><label className="form-label">Property name<input required minLength={2} className="field" value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Green Nest Residency" /></label><label className="form-label">Address<input className="field" value={address} onChange={(e) => setAddress(e.target.value)} placeholder="Area, city" /></label></FormFrame>; }
function RoomForm({ properties, busy, onSave }: { properties: Property[]; busy: boolean; onSave: (v: object) => void }) { const [property, setProperty] = useState(properties[0]?.id ?? ""); const [label, setLabel] = useState(""); const [floor, setFloor] = useState("Ground floor"); const [sharing, setSharing] = useState("2"); const [rent, setRent] = useState(""); return <FormFrame busy={busy} button="Create room & beds" onSubmit={(e) => { e.preventDefault(); onSave({ property_id: property, label, floor, sharing: Number(sharing), monthly_rent: Number(rent) }); }}><label className="form-label">Property<select required className="field" value={property} onChange={(e) => setProperty(e.target.value)}>{properties.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label><div className="grid grid-cols-2 gap-3"><label className="form-label">Room number<input required className="field" value={label} onChange={(e) => setLabel(e.target.value)} placeholder="204" /></label><label className="form-label">Floor<input required className="field" value={floor} onChange={(e) => setFloor(e.target.value)} /></label></div><div className="grid grid-cols-2 gap-3"><label className="form-label">Sharing<select className="field" value={sharing} onChange={(e) => setSharing(e.target.value)}>{[1, 2, 3, 4, 5, 6].map((n) => <option key={n} value={n}>{n} beds</option>)}</select></label><label className="form-label">Rent per month (₹)<input required min="1" type="number" className="field" value={rent} onChange={(e) => setRent(e.target.value)} placeholder="8500" /></label></div></FormFrame>; }
function TenantForm({ data, busy, onSave }: { data: Overview; busy: boolean; onSave: (v: object) => void }) { const available = data.rooms.flatMap((r) => r.beds.filter((b) => b.status === "available").map((b) => ({ ...b, room: r, property: data.properties.find((p) => p.id === r.property_id) }))); const [bed, setBed] = useState(available[0]?.id ?? ""); const selected = available.find((b) => b.id === bed); const [name, setName] = useState(""); const [email, setEmail] = useState(""); const [phone, setPhone] = useState(""); const [moveIn, setMoveIn] = useState(""); useEffect(() => setMoveIn(localDateInput()), []); return <FormFrame busy={busy} button="Onboard & allocate bed" onSubmit={(e) => { e.preventDefault(); if (selected) onSave({ property_id: selected.room.property_id, bed_id: bed, full_name: name, email, phone, move_in: moveIn }); }}><label className="form-label">Resident name<input required minLength={2} className="field" value={name} onChange={(e) => setName(e.target.value)} /></label><label className="form-label">Email<input required type="email" className="field" value={email} onChange={(e) => setEmail(e.target.value)} /></label><label className="form-label">Phone<input className="field" value={phone} onChange={(e) => setPhone(e.target.value)} /></label><label className="form-label">Available bed<select required className="field" value={bed} onChange={(e) => setBed(e.target.value)}>{available.map((b) => <option key={b.id} value={b.id}>{b.property?.name} · Room {b.room.label} · {b.label} ({money(b.room.monthly_rent)}/mo)</option>)}</select></label><label className="form-label">Move-in date<input required type="date" className="field" value={moveIn} onChange={(e) => setMoveIn(e.target.value)} /></label></FormFrame>; }
function InvoiceForm({ busy, onSave }: { busy: boolean; onSave: (v: object) => void }) { const [period, setPeriod] = useState(""); const [due, setDue] = useState(""); useEffect(() => { const month = localMonthInput(); setPeriod(month); setDue(`${month}-05`); }, []); return <FormFrame busy={busy} button="Generate invoices" onSubmit={(e) => { e.preventDefault(); onSave({ period, due_date: due }); }}><p className="text-sm leading-6 text-slate-500">Creates one rent invoice for each active resident. Existing invoices for the selected month are skipped.</p><label className="form-label">Billing month<input required type="month" className="field" value={period} onChange={(e) => { setPeriod(e.target.value); setDue(`${e.target.value}-05`); }} /></label><label className="form-label">Payment due date<input required type="date" className="field" value={due} onChange={(e) => setDue(e.target.value)} /></label></FormFrame>; }
function ComplaintForm({ data, initialTenant, busy, onSave }: { data: Overview; initialTenant: string; busy: boolean; onSave: (v: object) => void }) { const [tenant, setTenant] = useState(initialTenant || data.tenants[0]?.id || ""); const [title, setTitle] = useState(""); const [description, setDescription] = useState(""); const [category, setCategory] = useState("maintenance"); return <FormFrame busy={busy} button="Submit complaint" onSubmit={(e) => { e.preventDefault(); onSave({ tenant_id: tenant, title, description, category }); }}><label className="form-label">Resident{initialTenant ? <span className="field bg-slate-50">{data.tenants.find((t) => t.id === initialTenant)?.full_name ?? "Your account"}</span> : <select required className="field" value={tenant} onChange={(e) => setTenant(e.target.value)}>{data.tenants.map((t) => <option key={t.id} value={t.id}>{t.full_name}</option>)}</select>}</label><label className="form-label">Title<input required minLength={3} className="field" value={title} onChange={(e) => setTitle(e.target.value)} /></label><label className="form-label">Category<select className="field" value={category} onChange={(e) => setCategory(e.target.value)}>{["maintenance", "cleanliness", "electrical", "plumbing", "food", "general"].map((c) => <option key={c}>{c}</option>)}</select></label><label className="form-label">Details<textarea required minLength={3} rows={3} className="field" value={description} onChange={(e) => setDescription(e.target.value)} /></label></FormFrame>; }
function TenantView({ user, data, onComplaint }: { user: User; data: Overview; onComplaint: (tenantId: string) => void }) { const own = data.tenants.find((t) => t.email.toLowerCase() === user.email.toLowerCase()); return <div className="mt-8"><Panel title="Your resident portal" subtitle="Your StayWize information and requests" action={<button disabled={!own} onClick={() => own && onComplaint(own.id)} className="btn-primary">Raise a complaint</button>}><p className="text-sm text-slate-600">Welcome, {user.name}. Your resident account is active.</p>{own && <div className="mt-5 grid gap-4 sm:grid-cols-3"><Metric label="Assigned room" value={own.room || "—"} note={`Move-in ${own.move_in}`} icon="▦" tone="mint"/><Metric label="Monthly rent" value={money(own.monthly_rent)} note="Per month" icon="₹" tone="blue"/><Metric label="Property" value={data.properties.find((p) => p.id === own.property_id)?.name ?? "StayWize"} note="Your accommodation" icon="⌂" tone="purple"/></div>}{!own && <p className="mt-4 text-sm text-amber-700">Your resident profile has not been linked yet. Ask your property manager to finish your onboarding.</p>}<h3 className="mb-3 mt-8 text-sm font-semibold">Your rent invoices</h3>{data.invoices.filter((i) => own && i.tenant_id === own.id).length ? <InvoiceTable invoices={data.invoices.filter((i) => own && i.tenant_id === own.id)} /> : <p className="text-sm text-slate-500">No invoices are available yet.</p>}<h3 className="mb-3 mt-8 text-sm font-semibold">Your complaints</h3>{data.complaints.filter((c) => own && c.tenant_id === own.id).map((c) => <div key={c.id} className="flex items-center justify-between border-t py-3"><span className="text-sm">{c.title}</span><Status value={c.status}/></div>)}</Panel></div>; }
