import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import ChatWindow from "@/components/ChatWindow";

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

export default async function ChatPage() {
  const user = await getUser();
  if (!user) redirect("/");

  return <ChatWindow userName={user.name || user.email} />;
}
