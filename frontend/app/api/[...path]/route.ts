// Same-origin proxy to the private API. On Azure, sign-in happens in front of
// this app, so the API needs no public address of its own.
export const dynamic = "force-dynamic";

const ROUTES: Record<string, RegExp> = {
  GET: /^(analyze\/stream|report\/[\w-]+(\/full|\/word)?|reports|health)$/,
  POST: /^(analyze|documents)$/,
};

async function proxy(
  request: Request,
  { params }: { params: Promise<{ path: string[] }> },
): Promise<Response> {
  const api = process.env.MIRADOR_API_URL;
  const path = (await params).path.join("/");
  if (!api || !ROUTES[request.method]?.test(path)) {
    return new Response("Not found", { status: 404 });
  }

  // FormData sets a boundary that the API needs to read the file.
  const contentType = request.headers.get("Content-Type") ?? "application/json";
  const upstream = await fetch(`${api}/${path}${new URL(request.url).search}`, {
    method: request.method,
    headers: { "Content-Type": contentType },
    body: request.method === "POST" ? await request.arrayBuffer() : undefined,
    signal: request.signal,
    cache: "no-store",
  });

  const disposition = upstream.headers.get("Content-Disposition");
  return new Response(upstream.body, {
    status: upstream.status,
    headers: {
      ...(disposition && { "Content-Disposition": disposition }),
      "Content-Type": upstream.headers.get("Content-Type") ?? "application/json",
      "Cache-Control": "no-cache",
      "X-Accel-Buffering": "no",
    },
  });
}

export { proxy as GET, proxy as POST };
