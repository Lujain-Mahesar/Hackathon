# Project rules (read before every task)

## How to work
- Work in small steps. Do only what the prompt asks. Do not rewrite unrelated files.
- After each step, run the app or the tests and fix errors. Tell me the one command to run.
- Never print all the code in chat. Save to files and give me a 3-line summary.
- Code must be simple and readable by a student: short functions, clear names, a one-line docstring on each function, no clever tricks. The team must be able to explain and change it live.
- Use realistic fictional demo data. No lorem ipsum.

## Architecture (the jury checks this)
- Separate folders: pages/ (Streamlit UI only, no SQL and no business rules), services/ (business rules, validation, ownership checks), repositories/ (all SQL), core/ (config, password hashing, JWT), tests/.
- Every user-owned query filters by user_id. The user id comes from the validated JWT, never from the UI.
- Passwords are hashed with bcrypt. JWT is signed (HS256) with claims sub (user id), iat and exp. The secret comes from an environment variable, never hard-coded.
- Use database transactions when an operation changes several rows.
- Tests use pytest with a separate temporary SQLite database and never touch the demo database.
- Keep a README with run steps and a table that maps requirements to code and tests.

## Streamlit design rules
- Set colors in .streamlit/config.toml [theme] first. Use assets/style.css only for extras. Load Google Fonts: one serif for headings, one sans for body.
- One accent color, one dark color, one soft background. No purple or blue gradients, no neon, no emojis, no row of three identical icon cards. Editorial look: strong headings, generous space, left-aligned text.
- Use st.set_page_config(layout="wide") and st.navigation for pages. Never hide the sidebar with CSS after login.
- Never apply the custom font to icon elements ([data-testid="stIconMaterial"], .material-symbols-rounded), or icon names print as text.
- Button text must be readable in every state (normal, hover, disabled): set the color on "button p", "button div" and "button span".
- For tables use st.dataframe with column_config instead of building rows from st.columns. When st.columns is needed, use vertical_alignment="center".
- Draw divider lines with border-bottom on each row, never through text. Header labels use white-space: nowrap.
- Every page has an empty state, friendly error messages and a spinner for slow actions. Pages fit a 1366x768 laptop and stack on narrow screens.
- Charts use only the palette colors.
