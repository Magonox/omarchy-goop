.pragma library

// "Bring my goop here": which goop should come to which window. Pure, so it can be tested outside the shell.
//   perched: addresses that have a goop     geo: address -> {visible}     active: the focused window's address
// -> {do: "wiggle" | "move" | "add" | "none", to: address, from: address}
function plan(perched, geo, active) {
    var seen = function (a) { return !!geo[a] && geo[a].visible; };
    var to = seen(active) ? active : (Object.keys(geo).filter(seen)[0] || "");
    if (to === "") return { do: "none", to: "", from: "" };                          // nothing on screen to sit on
    if (perched.indexOf(to) >= 0) return { do: "wiggle", to: to, from: "" };
    var here = perched.filter(seen);
    if (here.length) return { do: "wiggle", to: here[0], from: "" };                 // one is already on this screen: show which
    if (perched.length) return { do: "move", to: to, from: perched[perched.length - 1] };
    return { do: "add", to: to, from: "" };
}
