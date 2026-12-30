import { NextResponse, type NextRequest } from "next/server";

// On Azure, Container Apps handles the GitHub sign-in, sets this header itself
// and drops any value sent from outside. It accepts every GitHub account, so
// the list of allowed ones is checked here, before any page or API call.
const USER_ID_HEADER = "x-ms-client-principal-id";

export function proxy(request: NextRequest): NextResponse {
  const allowed = process.env.MIRADOR_ALLOWED_GITHUB_IDS;
  // Not set: local use, without sign-in. Set but empty: nobody gets in.
  if (allowed === undefined) return NextResponse.next();

  const id = request.headers.get(USER_ID_HEADER);
  if (id && allowed.split(",").includes(id)) return NextResponse.next();
  return new NextResponse("This GitHub account is not allowed to use Mirador.", {
    status: 403,
  });
}

// The health probe runs without a user.
export const config = { matcher: "/((?!healthz$).*)" };
