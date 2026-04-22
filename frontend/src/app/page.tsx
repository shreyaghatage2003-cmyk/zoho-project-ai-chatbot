import { cookies } from "next/headers";
import { redirect } from "next/navigation";

async function getUser() {
  const cookieStore = await cookies();
  const session = cookieStore.get("session");
  if (!session) return null;
  try {
    const res = await fetch(
      `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/auth/me`,
      { headers: { Cookie: `session=${session.value}` }, cache: "no-store" }
    );
    if (!res.ok) return null;
    return res.json();
  } catch { return null; }
}

const features = [
  { icon: "⚡", title: "Natural Language", desc: "Ask in plain English — no commands to memorize" },
  { icon: "🔒", title: "Human-in-the-Loop", desc: "Every write action requires your explicit confirmation" },
  { icon: "🧠", title: "Smart Memory", desc: "Remembers your context across sessions automatically" },
  { icon: "🔗", title: "Live Zoho Sync", desc: "Real-time connection to your Zoho Projects account" },
];

export default async function Home() {
  const user = await getUser();
  if (user) redirect("/chat");

  return (
    <main className="min-h-screen bg-slate-950 flex items-center justify-center p-4">
      {/* Background gradient */}
      <div className="fixed inset-0 bg-gradient-to-br from-indigo-950/30 via-slate-950 to-slate-950 pointer-events-none" />
      <div className="fixed top-0 left-1/2 -translate-x-1/2 w-[600px] h-[300px] bg-indigo-600/10 blur-3xl rounded-full pointer-events-none" />

      <div className="relative w-full max-w-4xl mx-auto">
        <div className="grid lg:grid-cols-2 gap-12 items-center">

          {/* Left — branding */}
          <div>
            <div className="flex items-center gap-3 mb-8">
              <div className="w-10 h-10 rounded-xl bg-indigo-600 flex items-center justify-center font-bold text-lg shadow-lg shadow-indigo-900/50">
                Z
              </div>
              <span className="text-slate-400 text-sm font-medium tracking-wide uppercase">Zoho Projects AI</span>
            </div>

            <h1 className="text-4xl lg:text-5xl font-bold text-white leading-tight mb-4">
              Manage projects<br />
              <span className="text-indigo-400">with your voice</span>
            </h1>
            <p className="text-slate-400 text-base leading-relaxed mb-8">
              An AI assistant that connects directly to your Zoho Projects. Query tasks, manage workloads, and take actions — all through natural conversation.
            </p>

            <div className="grid grid-cols-2 gap-3">
              {features.map((f) => (
                <div key={f.title} className="bg-slate-900/60 border border-slate-800 rounded-xl p-3">
                  <div className="text-lg mb-1">{f.icon}</div>
                  <p className="text-white text-xs font-semibold mb-0.5">{f.title}</p>
                  <p className="text-slate-500 text-xs leading-relaxed">{f.desc}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Right — login card */}
          <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-8 shadow-2xl backdrop-blur-sm">
            <div className="text-center mb-8">
              <div className="w-14 h-14 rounded-2xl bg-indigo-600 flex items-center justify-center text-2xl font-bold mx-auto mb-4 shadow-lg shadow-indigo-900/50">
                Z
              </div>
              <h2 className="text-xl font-bold text-white mb-1">Welcome back</h2>
              <p className="text-slate-400 text-sm">Sign in with your Zoho account to continue</p>
            </div>

            <a
              href="http://localhost:8000/auth/login"
              className="flex items-center justify-center gap-3 w-full px-5 py-3 bg-indigo-600 hover:bg-indigo-500 active:bg-indigo-700 text-white font-semibold rounded-xl transition-all duration-150 text-sm shadow-lg shadow-indigo-900/30 hover:shadow-indigo-900/50"
            >
              <svg className="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M15.75 9V5.25A2.25 2.25 0 0013.5 3h-6a2.25 2.25 0 00-2.25 2.25v13.5A2.25 2.25 0 007.5 21h6a2.25 2.25 0 002.25-2.25V15M12 9l-3 3m0 0l3 3m-3-3h12.75" />
              </svg>
              Continue with Zoho
            </a>

            <div className="mt-6 pt-6 border-t border-slate-800">
              <p className="text-slate-500 text-xs text-center leading-relaxed">
                By signing in, you authorize this app to access your Zoho Projects data. Your credentials are never stored — only OAuth tokens.
              </p>
            </div>

            <div className="mt-4 flex items-center justify-center gap-4 text-xs text-slate-600">
              <span className="flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-green-500"></span>
                OAuth 2.0 Secured
              </span>
              <span className="flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-green-500"></span>
                No password stored
              </span>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
