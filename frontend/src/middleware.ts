import { NextResponse, type NextRequest } from "next/server";

const SESSION_COOKIE = "cw_session";

export function middleware(request: NextRequest) {
  const hasSession = Boolean(request.cookies.get(SESSION_COOKIE)?.value);
  const { pathname } = request.nextUrl;

  // The accept-invite page is public. Its session probe must not answer 401,
  // because older client code redirects to sign-in on any 401.
  if (pathname === "/api/me" && request.headers.get("referer")?.includes("/accept-invite/")) {
    return NextResponse.json(null);
  }

  // The only automatic redirect left: protect the app area from signed-out
  // visitors. Everything else navigates on a user click.
  const isAppArea =
    pathname.startsWith("/dashboard") ||
    pathname.startsWith("/cases") ||
    pathname.startsWith("/firm");

  if (isAppArea && !hasSession) {
    const url = request.nextUrl.clone();
    url.pathname = "/login";
    url.search = `?next=${encodeURIComponent(pathname)}`;
    return NextResponse.redirect(url);
  }

  return NextResponse.next();
}

export const config = {
  matcher: [
    "/dashboard/:path*",
    "/cases/:path*",
    "/firm/:path*",
    "/login",
    "/register",
    "/api/me",
  ],
};
