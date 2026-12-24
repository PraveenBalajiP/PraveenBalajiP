
import { initializeLocket } from "./locket.js";
import { initializeInteractions } from "./interactions.js";

document.addEventListener("DOMContentLoaded", () => {
    const message = document.getElementById("system-message");

    message.textContent = "INTERFACE ONLINE";

    initializeLocket();
    initializeInteractions();

    console.log("[SPIDERVERSE] Interface initialized.");
});
