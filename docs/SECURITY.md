# Security notes

Room2Move-AI is a public demo, but it is built to sensible web-security
defaults. This documents what's in place and what to tighten for a hardened
deployment.

## Frontend (static site)

- **Content-Security-Policy.** A restrictive CSP is embedded as a `<meta>` in
  every page ([`web/app/layout.tsx`](../web/app/layout.tsx)):
  `default-src 'self'`, `object-src 'none'`, `frame-ancestors 'none'`
  (clickjacking), `base-uri 'self'`, and `connect-src` limited to the site
  itself **plus the single configured API origin** (`NEXT_PUBLIC_API_BASE`).
  So the page can only call its own API, nothing else.
- **No secrets in the bundle.** `NEXT_PUBLIC_API_BASE` is a public URL by
  design; there are no keys or tokens in the frontend.
- **Input validation before upload.** Files are checked client-side for type
  (JPG/PNG/WebP) and size (≤ 10 MB) in [`web/lib/api.ts`](../web/lib/api.ts)
  before anything is sent. The API enforces its own limits regardless.
- **Request timeouts + abort.** Health checks (4 s) and uploads (90 s) use
  `AbortController`, so a hung/sleeping backend can't freeze the UI.
- **Output is escaped.** Detected labels are rendered as React text (auto-
  escaped); there is no `dangerouslySetInnerHTML` of API data.
- **`X-Content-Type-Options: nosniff`** and `referrer: strict-origin-when-
  cross-origin` are set.

### Hardening beyond `<meta>` (edge headers)

A static host like GitHub Pages can't set real HTTP response headers, so the
CSP ships as a `<meta>` tag (honoured by browsers, but it can't express
`frame-ancestors` as strongly as a header, nor set HSTS). For a hardened
setup, serve the frontend behind a host/CDN that sets headers — e.g. Vercel
(`vercel.json`) or Cloudflare — with:

```
Content-Security-Policy: <same policy as the meta tag>
Strict-Transport-Security: max-age=63072000; includeSubDomains; preload
X-Frame-Options: DENY
X-Content-Type-Options: nosniff
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: camera=(), microphone=(), geolocation=()
```

## Backend (API)

- **CORS allow-list.** Only the origins in `ROOM2MOVE_CORS_ORIGINS` may call
  the API from a browser (set it to your exact frontend origin, e.g.
  `https://sreehariah.com`). Default is localhost for dev.
- **Upload guard.** `/inventory` rejects empty uploads (400), oversized
  bodies (413, 25 MB cap) and undecodable images (422).
- **No persistence / no auth surface.** The API is stateless — it reads an
  uploaded image and returns JSON. It stores nothing and has no login,
  database or user data to leak.
- **Pin/limit for production.** For a public endpoint you'd add rate limiting
  (e.g. a reverse proxy or slowapi) and possibly an API key or Turnstile, to
  stop abuse of the inference endpoint. Not enabled in the demo.

## Not in scope (demo)

Authentication, multi-tenant isolation, audit logging, and DoS protection are
out of scope for this portfolio demo. The pieces above make it safe to host
publicly as a showcase; a production deployment serving real customers would
add the edge headers and rate limiting noted above.
