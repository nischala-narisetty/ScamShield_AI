import { createServerClient, type CookieOptions } from "@supabase/ssr";
import { NextResponse, type NextRequest } from "next/server";

// Routes containing private user data require authentication.
// Analysis tools (/scanner, /link-analyzer, /ask-before-click, /assistant) work
// both signed-out (without saving history) and signed-in (saving privately via RLS).
const PROTECTED_PREFIXES = [
  "/dashboard",
  "/intelligence",
  "/history",
  "/reports",
  "/profile",
  "/settings",
];

export async function updateSession(request: NextRequest) {
  let response = NextResponse.next({ request });

  const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const supabaseKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;

  const isPlaceholder = (v?: string) => {
    if (!v || !v.trim()) return true;
    const l = v.toLowerCase();
    return (
      l.includes("your-project") ||
      l.includes("your-supabase") ||
      l.includes("your-anon-key") ||
      l.includes("placeholder")
    );
  };

  // If Supabase env vars are not yet configured, let the app render so users see
  // a clear setup notice instead of crashing with a 500 error.
  if (isPlaceholder(supabaseUrl) || isPlaceholder(supabaseKey)) {
    return response;
  }

  const supabase = createServerClient(supabaseUrl!, supabaseKey!, {
    cookies: {
      getAll() {
        return request.cookies.getAll();
      },
      setAll(cookiesToSet: { name: string; value: string; options?: CookieOptions }[]) {
        cookiesToSet.forEach(({ name, value }) => request.cookies.set(name, value));
        response = NextResponse.next({ request });
        cookiesToSet.forEach(({ name, value, options }) =>
          response.cookies.set(name, value, options)
        );
      },
    },
  });

  const {
    data: { user },
  } = await supabase.auth.getUser();

  const pathname = request.nextUrl.pathname;
  const isProtected = PROTECTED_PREFIXES.some(
    (p) => pathname === p || pathname.startsWith(p + "/")
  );

  if (isProtected && !user) {
    const loginUrl = request.nextUrl.clone();
    loginUrl.pathname = "/login";
    loginUrl.searchParams.set("next", pathname);
    return NextResponse.redirect(loginUrl);
  }

  return response;
}
