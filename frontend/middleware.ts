/**
 * Next.js middleware — protects dashboard routes by checking for the auth cookie.
 * Runs on the edge before any page renders.
 */
import { NextRequest, NextResponse } from "next/server";

const TEACHER_PROTECTED = ["/dashboard", "/assignments", "/students", "/review", "/class-codes"];
const TEACHER_AUTH_ROUTES = ["/login", "/register"];

const STUDENT_LOGIN = "/student/login";
const STUDENT_PROTECTED_PREFIX = "/student";

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const teacherToken = request.cookies.get("access_token")?.value;
  const studentToken = request.cookies.get("student_access_token")?.value;

  // ── Student portal ──────────────────────────────────────────────────────
  if (pathname.startsWith(STUDENT_PROTECTED_PREFIX)) {
    const onStudentLogin = pathname.startsWith(STUDENT_LOGIN);
    if (!onStudentLogin && !studentToken) {
      const url = request.nextUrl.clone();
      url.pathname = STUDENT_LOGIN;
      url.searchParams.set("next", pathname);
      return NextResponse.redirect(url);
    }
    if (onStudentLogin && studentToken) {
      const url = request.nextUrl.clone();
      url.pathname = "/student";
      return NextResponse.redirect(url);
    }
    return NextResponse.next();
  }

  // ── Teacher app ─────────────────────────────────────────────────────────
  const isProtected = TEACHER_PROTECTED.some((p) => pathname.startsWith(p));
  const isAuthRoute = TEACHER_AUTH_ROUTES.some((p) => pathname.startsWith(p));

  if (isProtected && !teacherToken) {
    const url = request.nextUrl.clone();
    url.pathname = "/login";
    url.searchParams.set("next", pathname);
    return NextResponse.redirect(url);
  }

  if (isAuthRoute && teacherToken) {
    const url = request.nextUrl.clone();
    url.pathname = "/dashboard";
    return NextResponse.redirect(url);
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico|api).*)"],
};
