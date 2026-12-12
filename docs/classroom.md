# Google sign-in and Classroom (#181)

Three levels, all on the teacher side:
1. **Share buttons** (#167, no sign-in): Classroom's own share link opens with a post ready; works everywhere.
2. **One-click Google sign-in** (login page, «Entra com a docent» → «Continua amb Google»): signs the teacher in and
   connects Classroom with a single consent. The teacher page shows their name where the Classroom status is.
3. **Classroom link**: import the teacher's Classroom courses as Saltacontes classes («Importa les classes de
   Classroom»), link a class to a course, publish tales as assignments and send the **follow-up report as a draft**
   assignment (Classroom shows drafts to teachers only). Code: `backend/app/core/classroom.py` (client),
   `features/classroom/`.

Students keep signing in with nickname + class code; Google is for teachers only.

What goes to Google: links to Saltacontes with the class code; in the teacher-only draft, nicknames and numbers
(`domain/informe.py`). What is read from Google: the teacher's name and e-mail (OpenID userinfo) and their course
names. **No roster, no student data.** Tokens and sign-in sessions live in server memory only (never in logs, the
browser or the saved state file); after a restart the teacher signs in again.

## Modes
- `CLASSROOM_PROVIDER=mock` (default): a fake teacher «Mestra de prova» (mestra@prova.cat) with two courses; sign-in
  returns immediately. Demo and tests.
- `CLASSROOM_PROVIDER=google`: the real thing. Without client id/secret the login page says it is not active yet and
  the teacher page keeps the share buttons.

## Set up the real Google client (a person, ~20 min, once)
Deployment: a Cloudflare **named tunnel** with a fixed HTTPS domain (see `docs/desplegament.md`, «Later, with the
domain»). Say it is `https://saltacontes.example.org`; Google only accepts a stable address, so a quick
`trycloudflare.com` URL (it changes every restart) will not do.

1. Google Cloud console → new project → **APIs & Services → Library → Google Classroom API → Enable**.
2. **OAuth consent screen** (Google Auth Platform): User type **External**, publishing status **Testing**. App name
   «Saltacontes», support e-mail yours. Scopes: `openid`, `email`, `profile`,
   `…/auth/classroom.courses.readonly`, `…/auth/classroom.coursework.students`.
   **Test users: add the teacher's Google account** (up to 100; only listed accounts can sign in while in Testing).
   (A school with Google Workspace can choose *Internal* instead: no test users, only school accounts.)
3. **Credentials → Create credentials → OAuth client ID → Web application**. Add exactly ONE authorised redirect URI:
   ```
   https://saltacontes.example.org/api/classroom/callback
   ```
   Both flows (login page and class page) use this same callback. For a local try: `http://127.0.0.1:8000/api/classroom/callback`.
4. In the backend's `.env` (the person pastes them; never in git, chats or screenshots):
   ```
   CLASSROOM_PROVIDER=google
   GOOGLE_CLIENT_ID=…
   GOOGLE_CLIENT_SECRET=…
   PUBLIC_BASE_URL=https://saltacontes.example.org
   ```
   `PUBLIC_BASE_URL` (no trailing slash) is used for the OAuth redirect and for links in Classroom posts; when set it
   always wins over the address the request arrived on (behind the tunnel the server only sees `127.0.0.1`).
5. Restart the server. Login page → «Entra com a docent» → «Continua amb Google».

**«Google hasn't verified this app»**: expected in Testing mode. The test user clicks *Advanced → Go to Saltacontes
(unsafe)* and accepts the permissions. Refresh tokens of Testing apps expire after 7 days (sign in again).

## Demo server tips
`DEMO_SEED=1` fills the empty class `DEMO` with a sample class (8 nicknames, 2 groups, 3 tasks, reading history);
`PERSIST=1` keeps teacher data across restarts in `estat-demo.json` (repo root, git-ignored); add `PERSIST_PROGRES=1` to
keep the children's numbers too. See `.env.example`. Teacher classes are saved per Google e-mail, so the same teacher
finds them on any device.

Limits: the Classroom API only lets the OAuth project that created an assignment change it later; the app only
creates. Only active courses where the teacher is a teacher are imported (at most 50).
