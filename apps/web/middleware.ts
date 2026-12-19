import { NextRequest, NextResponse } from "next/server";

export async function middleware(request: NextRequest) {
  const studio = request.nextUrl.pathname === "/firmware" || request.nextUrl.pathname.startsWith("/firmware/");
  const cookie = request.cookies.get("h2t_session")?.value;
  if (!cookie) {
    const url = new URL("/", request.url);
    url.searchParams.set("next", request.nextUrl.pathname);
    return NextResponse.redirect(url);
  }
  try {
    const result = await fetch(
      `${process.env.API_INTERNAL_URL || "http://127.0.0.1:8000"}/api/v1/firmware/${studio ? "studio/access" : "access"}`,
      { headers: { Cookie: `h2t_session=${cookie}` }, cache: "no-store" },
    );
    if (result.status === 401) {
      const url = new URL("/", request.url);
      url.searchParams.set("next", request.nextUrl.pathname);
      return NextResponse.redirect(url);
    }
    if (!result.ok) {
      const denied = result.status === 403;
      return new NextResponse(
        `<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>H2T · Quyền nạp firmware</title></head><body style="margin:0;background:#f5f6f2;color:#274735;font:16px Arial,sans-serif;display:grid;place-items:center;min-height:100vh"><main style="max-width:460px;padding:36px"><p style="font-size:12px;letter-spacing:2px;color:#839574">H2T SMART GARDEN</p><h1 style="font-size:28px">${denied ? (studio ? "Firmware Studio dành cho quản trị viên" : "Chưa được cấp quyền flash") : "Chưa thể kiểm tra quyền truy cập"}</h1><p style="line-height:1.8;color:#7d8e75">${denied ? (studio ? "Chỉ SUPER_ADMIN hoặc PLATFORM_ADMIN được mở trang thiết kế firmware. Quyền flash không cấp quyền Studio." : "Chỉ admin hoặc tài khoản được admin cho phép mới sử dụng trang nạp firmware. Liên hệ admin để được cấp quyền.") : "Dịch vụ xác thực tạm thời không khả dụng. Hãy thử lại sau."}</p><a href="/" style="color:#315c40">Về khu vườn</a></main></body></html>`,
        {
          status: denied ? 403 : 503,
          headers: {
            "Content-Type": "text/html;charset=utf-8",
            "Cache-Control": "private, no-store",
            Vary: "Cookie",
            "Permissions-Policy": "serial=()",
          },
        },
      );
    }
    const response = NextResponse.next();
    response.headers.set("Cache-Control", "private, no-store");
    response.headers.set("Vary", "Cookie");
    return response;
  } catch {
    return new NextResponse(
      "Dịch vụ kiểm tra quyền nạp firmware tạm thời không khả dụng.",
      { status: 503, headers: { "Cache-Control": "private, no-store" } },
    );
  }
}
export const config = { matcher: ["/flash/:path*", "/firmware/:path*"] };
