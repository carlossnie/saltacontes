# Google Classroom link (#181)

Two levels, both on the teacher page (Classroom tab):
1. **Share buttons** (#167, no sign-in): Classroom's own share link opens with a post ready; works everywhere.
2. **Signed-in link** (this doc): the teacher signs in with Google once, links the class code to one of their courses,
   publishes assigned tales as assignments («⚡ Publica ara») and sends the **follow-up report as a draft assignment**
   (Classroom shows drafts to teachers only). Code: `backend/app/core/classroom.py` (client), `features/classroom/`.

What goes to Google: links to Saltacontes with the class code; in the teacher-only draft, nicknames and numbers
(`domain/informe.py`). What is read from Google: the teacher's course names. No roster, no student data. Tokens,
links and history live in server memory only.

## Modes
- `CLASSROOM_PROVIDER=mock` (default): a fake teacher with two courses; sign-in returns immediately. Demo and tests.
- `CLASSROOM_PROVIDER=google`: the real API. Without a client id/secret the page says so and keeps the share buttons.

## Set up the real Google client (a person, ~15 min, once per school)
1. Google Cloud console → new project → **APIs & Services → Library → Google Classroom API → Enable**.
2. **OAuth consent screen**: User type *Internal* if the school has Google Workspace (only school accounts), else
   *External* in testing mode with the teachers as test users. Scopes:
   `classroom.courses.readonly`, `classroom.coursework.students`.
3. **Credentials → Create credentials → OAuth client ID → Web application**. Authorised redirect URI:
   `<PUBLIC_BASE_URL>/api/classroom/callback` (for a local try: `http://127.0.0.1:8000/api/classroom/callback`).
4. In the backend's `.env` (the person pastes them; never in git, chats or screenshots):
   ```
   CLASSROOM_PROVIDER=google
   GOOGLE_CLIENT_ID=…
   GOOGLE_CLIENT_SECRET=…
   PUBLIC_BASE_URL=http://127.0.0.1:8000
   ```
5. Restart the server, open the teacher page → Classroom → «Connecta amb Google Classroom».

Limits: the Classroom API only lets the OAuth project that created an assignment change it later; the app only creates.
Sessions end when the server restarts (sign in again).
