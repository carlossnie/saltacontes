// Door of the logged-in pages: without a session (set by entrar/ when the child enters), go to the landing.
// Classic script loaded in <head> so the old page never flashes. `?sessio=0` on any page logs out.
if (new URLSearchParams(location.search).get("sessio") === "0") localStorage.removeItem("sessio");
if (!localStorage.sessio) location.replace("/static/benvinguda/index.html");
