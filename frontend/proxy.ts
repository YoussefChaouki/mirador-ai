import { NextResponse, type NextRequest } from "next/server";

// On Azure, Container Apps handles the GitHub sign-in, sets this header itself
// and drops any value sent from outside. It accepts every GitHub account, so
// the list of allowed ones is checked here, before any page or API call.
const USER_ID_HEADER = "x-ms-client-principal-id";

// Azure sends traffic only to a version that answers here. Versions older than
// this check do not, so rolling back to one cannot open the site to everyone.
const ACCESS_PROBE = "/healthz/access";

export function proxy(request: NextRequest): NextResponse {
  const allowed = process.env.MIRADOR_ALLOWED_GITHUB_IDS;
  if (request.nextUrl.pathname === ACCESS_PROBE) {
    return new NextResponse(null, { status: allowed === undefined ? 404 : 200 });
  }

  // Not set: local use, without sign-in. Set but empty: nobody gets in.
  if (allowed === undefined) return NextResponse.next();

  const id = request.headers.get(USER_ID_HEADER);
  if (id && allowed.split(",").includes(id)) return NextResponse.next();
  return new NextResponse("This GitHub account is not allowed to use Mirador.", {
    status: 403,
  });
}

export const config = { matcher: "/((?!healthz$).*)" };
