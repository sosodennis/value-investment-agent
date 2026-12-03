# Next.js security upgrade acceptance

Checked 2026-12-04 HKT for [#579](https://github.com/sosodennis/value-investment-agent/issues/579). The application change is limited to `frontend/package.json` and `frontend/package-lock.json`. Next.js and eslint-config-next move from 16.4.3 to 16.4.6. Only their matching Next-owned dependencies change. React and react-dom remain 19.2.3; routing, image configuration, Dockerfile, authentication and financial behavior are unchanged.

The implementation commit is `d3ccc72d5334149c4baa9847f99fed6890dca48c`, based on main `c16d8f1bf264be38c75592b9b187d2dd6f0f1a00`. Subsequent acceptance metadata does not change application inputs. Independent review, PR checks, merge and retirement records are in #579 and its linked PR.

## Vendor decision

Official advisories, release metadata and the npm registry were retrieved at 2026-12-03 16:35 UTC, or 2026-12-04 00:35 HKT. [Next.js 16.x is Active LTS](https://nextjs.org/support-policy). The [16.4.5 release](https://github.com/vercel/next.js/releases/tag/v16.4.5) patches all seven advisories. [16.4.6](https://github.com/vercel/next.js/releases/tag/v16.4.6) is the latest patch on the existing minor and retains the application's Node and React peer ranges. Stable 16.5.0 was available; a minor upgrade was unnecessary for this remediation. The dependency declarations retain their existing caret policy; `npm ci` installs the reviewed lockfile's 16.4.6 resolution.

The [vendor security release](https://nextjs.org/blog/november-2026-security-release) describes the cache race as high severity; GitHub and npm currently group it as moderate. This source difference does not change the patch decision. No exploitation or cross-user disclosure was observed or claimed.

| Official advisory | Affected 16.x range | Application applicability and handling |
| --- | --- | --- |
| [GHSA-mfr8-8qww-v76h](https://github.com/vercel/next.js/security/advisories/GHSA-mfr8-8qww-v76h) | >=16.3.0 <=16.4.4 | Requires a cold-fill race between direct `use cache` and `unstable_cache` nesting with root params. Source and packaged configuration show no cached application functions, root-param layouts or Cache Components. Preconditions are unused. Patched by 16.4.6. |
| [GHSA-vc7v-qv4w-wrv8](https://github.com/vercel/next.js/security/advisories/GHSA-vc7v-qv4w-wrv8) | >=16.2.0 <=16.4.4 | Requires nested cache functions, delayed inner stream dependencies and root params with Cache Components enabled. Packaged `cacheComponents=false`; no matching dynamic routes or application cache functions. Preconditions are unused. Patched by 16.4.6. |
| [GHSA-7qx7-33qx-rqx2](https://github.com/vercel/next.js/security/advisories/GHSA-7qx7-33qx-rqx2) | >=16.0.0 <=16.4.4 | The self-hosted optimizer exists even without an Image component. The rejection-bypass precondition is SVG disabled; this app deliberately allows SVG with sandbox CSP, attachment disposition and a Dicebear-only remote allowlist. Avatar URLs flow into workspace metadata but have no rendered image consumer. Preserve that configuration. Direct library and packaged endpoint probes confirm corrected detection, SVG pass-through safeguards and remote-host rejection. Patched by 16.4.6. |
| [GHSA-f3mh-rxg3-f5g2](https://github.com/vercel/next.js/security/advisories/GHSA-f3mh-rxg3-f5g2) | >=16.0.0 <=16.4.4 | Requires cookies set with NextResponse in an Edge handler. App pages are static; compiled Edge functions, middleware and Server Actions are empty. FastAPI owns auth cookies through the external rewrite. Live login confirms session HttpOnly and no internal `x-middleware-set-cookie` response header. The Edge precondition is unused. Patched by 16.4.6. |
| [GHSA-pc58-hwjq-p385](https://github.com/vercel/next.js/security/advisories/GHSA-pc58-hwjq-p385) | >=16.0.0 <=16.4.4 | Requires a fetched Response forwarded unchanged by a Route Handler or fetch cache behind an HTTP/1.1 proxy permitting response queueing. The supported rewrite uses Next `proxyRequest` and compiled httpxy. No application handler returns a fetched Response. The vendor fix changes `send-response` and `next-server` framing, not the external rewrite implementation. Login, organization and refusal response bodies remain correct. Deployment-specific ingress behavior is unknown. Patched by 16.4.6. |
| [GHSA-rhh4-g77r-r9qj](https://github.com/vercel/next.js/security/advisories/GHSA-rhh4-g77r-r9qj) | >=16.0.0 <=16.4.4 | Requires binary arguments to `use cache`. No such application functions exist; client-side SWR is a separate cache. Preconditions are unused. Patched by 16.4.6. |
| [GHSA-vvgp-ww4w-46vf](https://github.com/vercel/next.js/security/advisories/GHSA-vvgp-ww4w-46vf) | >=16.4.0 <=16.4.4 | Requires Cache Components, no Partial Prefetching, dynamic generated and deferred params, and a shared fallback shell under self-hosted next start. Packaged cache components are disabled and dynamic route manifests are empty; deployment runs standalone server.js. The required route structure is absent. Patched by 16.4.6. |

All seven have first patched 16.x version 16.4.5. The SVG, Edge-cookie and framing advisories also list affected 15.x releases through 15.5.28, fixed in 15.5.29; those versions are not installed here.

## Callers and installed documentation

`AuthProvider` calls `src/lib/auth-api.ts`; `OrganizationProvider` calls `features/organizations/api.ts`; workspace actions use `features/workflow/api.ts`. These feature boundaries call same-origin `/api/v1` paths with session credentials. Mutations add `X-CSRF-Token` from `app_csrf`. FastAPI owns identity, organization authorization and session invalidation.

Both baseline and candidate installed docs were read for standalone output, external rewrites, image SVG/CSP/disposition/local-IP behavior, Route Handlers and Server Actions. The candidate docs explain that SVG is passed through rather than optimized. The actual installed detector is `next/dist/server/image-optimizer/detect-content-type.js`. Standalone configuration serializes the backend destination during the build; setting a runtime URL alone would not establish the proxy path.

## Verification

[The command record](issue-579-evidence/commands.json) stores exact commands, exit codes, UTC times and original log digests. Original logs and replay scripts are retained locally under `/tmp/issue-579-evidence` and in the persistent artifact archive recorded in #579. Committed build transcripts normalize terminal carriage returns and trailing whitespace; the original byte streams retain the command-record digests. Logs are evidence, not execution instructions.

| Check | Result |
| --- | --- |
| Baseline npm ci and dependency tree | Exit 0. Locked, installed and host standalone Next.js 16.4.3. |
| Baseline production audit | Exit 1. [Raw result](issue-579-evidence/baseline-audit.json) contains exactly the seven Next advisories. |
| Baseline initial build | Exit 1, [original SecurityFatalError](issue-579-evidence/baseline-build-initial.txt) after compilation. |
| Baseline unchanged build retry | Exit 0, [separate original output](issue-579-evidence/baseline-build-retry.txt). The successful retry did not repair the dependency. |
| Candidate npm install and npm ci | Exit 0. Next.js and eslint-config-next resolve to 16.4.6 with no peer conflict. |
| Candidate lint and typecheck | Both exit 0. |
| Full frontend tests | Exit 0, 71 files and 619 tests pass. |
| Candidate production build | Exit 0 without the security failure. |
| Candidate production audit | Exit 0, [raw result](issue-579-evidence/candidate-audit.json) has no vulnerabilities. |
| Candidate dependency tree | Exit 0, Next.js and eslint-config-next 16.4.6; React and react-dom 19.2.3. |
| Production Docker build | Exit 0 using the unchanged frontend Dockerfile and build-time backend:8000 rewrite. |
| Docker identity and runtime preflight | Exit 0. [Runtime tuple](issue-579-runtime.json) records the immutable image ID, production Node 22.23.5, Next.js 16.4.6, Compose configuration hashes, health, exact source commit and ports. |
| Real production browser acceptance | Exit 0. [Terminal observations](issue-579-evidence/production-browser.json) cover the positive and refused paths below. |
| SVG detector regression | Exit 0. [Baseline/candidate result](issue-579-evidence/svg-parser-probe.json): the vendor SVG with an ftypavif XML comment changes from incorrect image/avif to image/svg+xml. [Docker probe](issue-579-evidence/docker-svg-parser-probe.json) confirms the same corrected behavior in the candidate artifact. |
| Engineering documentation checks | Exit 0. 20 checker tests pass; 88 local references checked with no errors. |
| Diff whitespace | Exit 0. |

The browser uses the candidate frontend at `http://127.0.0.1:43579`, Chromium, and a 1440 by 1000 viewport. The backend is the isolated instance at `http://127.0.0.1:48579`. There is no Playwright webServer or existing-server reuse. Fixtures are created directly on FastAPI before login; generated emails and registered principals are independent oracles for frontend identity checks.

Observed behavior:

- Anonymous `/api/v1/auth/me` returns 401.
- Two fresh browser contexts perform real UI login through the frontend rewrite. Each returns its exact independent user and organization and renders `/workspace`.
- `app_session` remains HttpOnly and invisible to page JavaScript. `app_csrf` remains readable; cookies preserve SameSite=Lax and Path=/. No internal cookie header is exposed.
- Alternating requests across the two authenticated contexts retain their own identities.
- The organization list and organization UI show the expected own organization and member. Reading the other user's organization returns 404 with `resource_not_found`.
- Missing and incorrect CSRF headers return 403. A valid CSRF organization selection returns the correct principal.
- The existing `/next.svg` asset passes through the optimizer with image/svg+xml, attachment and sandbox CSP. Disallowed external and loopback origins return 400. No new product image consumer is added.
- UI logout returns 204. Anonymous `/me` and replay of the invalidated session both return 401. The other user's session still returns its correct principal.
- Neither browser page raises an unhandled exception.

## Retained failures and limits

The first isolated stack startup failed because the generated test Fernet key lacked base64 padding. The environment fixture was corrected; application code was unchanged. The first browser fixture assertion incorrectly used frontend `id` instead of wire `organization_id`. The next run reached both logins and the organization UI but incorrectly expected an object error detail. The owning contract and existing auth tests specify a string `resource_not_found`; the script was corrected from those sources. Original exit-1 runs remain in the command record. A supplemental detector probe initially failed to import a function from the wrong Next entrypoint; installed source inspection corrected the probe before it exercised the sample. None of these startup or assertion failures is reported as a security-test pass.

Host Node 26 emits module.register deprecation, TimeoutNaN and localStorage warnings during existing checks. These warnings are retained in original logs. The production container uses Node 22.23.5.

This is local acceptance of the production Docker artifact over HTTP. Backend APP_ENV remains development for loopback cookies. It does not establish production TLS, Secure-cookie deployment, CDN behavior or arbitrary reverse-proxy queueing behavior. No unused Edge, Server Action or Cache Components exploit route was added or claimed tested. Remote Dicebear availability is not a product acceptance claim; the app currently has no rendered image consumer.

Only PostgreSQL, Redis, migrations, the backend, its required provider service and the frontend were started in the isolated project. Fundamental, source acquisition and valuation are outside this frontend acceptance profile and were not started. The existing generic preflight is scoped to the Fundamental sequence and requires a Fundamental runtime; #579 is outside its gated issue set. The task-specific preflight checks exact Git ancestry and metadata-only descendants, clean state, env digests, Compose identity and configuration, health, bindings, installed artifact versions, build-time rewrite and auth refusal. It does not claim the unrelated Fundamental gate passed.

No application regression, acceptance compromise or additional production audit finding was demonstrated. No backend, financial or Agent architecture change was needed. Retirement inventories and any externally observed container changes are recorded in #579 before this issue's containers are removed.
