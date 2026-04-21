import { cookies } from "next/headers";
import { redirect } from "next/navigation";

async function getUser() {
  const cookieStore = await cookies();
  const session = cookieStore.get("session");
  if (!session) return null;
  try {
    const res = await fetch(
      `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/auth/me`,
      {
        headers: { Cookie: `session=${session.value}` },
        cache: "no-store",
      }
    );
    if (!res.ok) return null;
    return res.json();
  } catch {
    return null;
  }
}

export default async function Home() {
  const user = await getUser();
  if (user) redirect("/chat");

  return (
    <main className="min-h-screen flex items-center justify-center bg-gray-950">
      <div className="text-center max-w-md px-6">
        {/* Logo */}
        <div className="w-16 h-16 rounded-2xl bg-indigo-600 flex items-center justify-center text-2xl font-bold mx-auto mb-6 shadow-lg shadow-indigo-900/50">
          Z
        </div>

        <h1 className="text-3xl font-bold text-white mb-3">Zoho Projects AI</h1>
        <p className="text-gray-400 mb-8 text-sm leading-relaxed">
          A conversational AI assistant for your Zoho Projects. Query tasks,
          manage projects, and take actions — all through natural language.
        </p>

        <a
          href="http://localhost:8000/auth/login"
          className="inline-flex items-center gap-2 px-6 py-3 bg-indigo-600 hover:bg-indigo-500 active:bg-indigo-700 text-white font-semibold rounded-xl transition-colors text-sm shadow-md"
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M15.75 9V5.25A2.25 2.25 0 0013.5 3h-6a2.25 2.25 0 00-2.25 2.25v13.5A2.25 2.25 0 007.5 21h6a2.25 2.25 0 002.25-2.25V15M12 9l-3 3m0 0l3 3m-3-3h12.75" />
          </svg>
          Sign in with Zoho
        </a>

        <div className="mt-10 grid grid-cols-2 gap-3 text-left">
          {[
            { icon: "🔍", text: "List your projects & tasks" },
            { icon: "✅", text: "Create & update tasks" },
            { icon: "👥", text: "View team workload" },
            { icon: "🔒", text: "Confirm before any change" },
          ].map((item) => (
            <div key={item.text} className="flex items-center gap-2 bg-gray-900 rounded-lg px-3 py-2">
              <span>{item.icon}</span>
              <span className="text-xs text-gray-400">{item.text}</span>
            </div>
          ))}
        </div>

        <p className="text-xs text-gray-600 mt-6">
          You&apos;ll be redirected to Zoho to authorize access.
        </p>
      </div>
    </main>
  );
}
