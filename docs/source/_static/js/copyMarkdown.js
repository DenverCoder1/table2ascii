(() => {
    const timers = new WeakMap();
    let lastMessage = "";

    function fencedCode(code, language) {
        const runs = code.match(/`{3,}/g) || [];
        const fence = "`".repeat(Math.max(3, ...runs.map(run => run.length + 1)));
        return `\n\n${fence}${language}\n${code}\n${fence}\n\n`;
    }

    function tableCell(text, node) {
        const prefix = node === node.parentElement.firstElementChild ? "| " : " ";
        return prefix + text.trim().replace(/\|/g, "\\|").replace(/\n+/g, "<br>") + " |";
    }

    function report(button, message, copied = false) {
        const status = button.nextElementSibling;
        clearTimeout(timers.get(button));
        if (message === lastMessage) {
            message += "\u00a0";
        }
        lastMessage = message;
        button.toggleAttribute("data-copied", copied);
        status.textContent = message;
        timers.set(button, setTimeout(() => {
            status.textContent = "";
            button.removeAttribute("data-copied");
        }, 3000));
    }

    function pageMarkdown(article) {
        const content = article.cloneNode(true);
        content.querySelectorAll(
            ".headerlink, .copybtn, .linenos, .viewcode-link, script, style, button"
        ).forEach(node => node.remove());
        content.querySelectorAll("a[href], img[src]").forEach(node => {
            const attribute = node.tagName === "A" ? "href" : "src";
            node.setAttribute(attribute, new URL(node.getAttribute(attribute), document.baseURI).href);
            node.removeAttribute("title");
        });
        content.querySelectorAll("pre").forEach(node => {
            const highlight = node.closest('[class*="highlight-"]');
            const language = highlight && Array.from(highlight.classList)
                .find(name => name.startsWith("highlight-"));
            node.dataset.language = language ? language.slice("highlight-".length) : "";
        });
        // The GFM plugin indexes table childNodes, including formatting whitespace.
        content.querySelectorAll("table, thead, tbody, tfoot, tr").forEach(node => {
            Array.from(node.childNodes).forEach(child => {
                if (child.nodeType === Node.TEXT_NODE && !child.textContent.trim()) {
                    child.remove();
                }
            });
        });
        content.querySelectorAll("table").forEach(node => {
            if (!node.rows.length) {
                node.remove();
            }
        });

        const converter = new TurndownService({
            headingStyle: "atx",
            bulletListMarker: "-",
            codeBlockStyle: "fenced",
            blankReplacement: (text, node) => {
                if (node.nodeName === "TH" || node.nodeName === "TD") {
                    return tableCell("", node);
                }
                return node.isBlock ? "\n\n" : "";
            },
        });
        converter.use(turndownPluginGfm.gfm);
        converter.addRule("tableCell", {
            filter: ["th", "td"],
            replacement: tableCell,
        });
        converter.addRule("sphinxCode", {
            filter: "pre",
            replacement: (text, node) => {
                const code = node.textContent.replace(/\n$/, "");
                const language = node.dataset.language === "default" ? "" : node.dataset.language;
                return fencedCode(code, language);
            },
        });
        converter.addRule("definitionTerm", {
            filter: "dt",
            replacement: text => `\n\n**${text.trim()}**\n\n`,
        });
        converter.addRule("definitionBody", {
            filter: "dd",
            replacement: text => `\n\n${text.trim()}\n\n`,
        });
        converter.addRule("signature", {
            filter: node => node.tagName === "DT" && node.classList.contains("sig"),
            replacement: (text, node) => {
                const signature = node.textContent.trim();
                return fencedCode(signature, "python");
            },
        });
        converter.addRule("admonition", {
            filter: node => node.classList.contains("admonition"),
            replacement: text => `\n\n> ${text.trim().replace(/\n/g, "\n> ")}\n\n`,
        });
        converter.addRule("complexTable", {
            filter: node => node.tagName === "TABLE" &&
                Boolean(node.querySelector('[colspan]:not([colspan="1"]), [rowspan]:not([rowspan="1"])')),
            replacement: (text, node) => `\n\n${node.outerHTML}\n\n`,
        });
        return converter.turndown(content).trim() + "\n";
    }

    async function copy(button) {
        try {
            if (typeof TurndownService === "undefined" || typeof turndownPluginGfm === "undefined") {
                throw new Error("Markdown converter could not be loaded from the CDN.");
            }
            const article = document.querySelector("article.bd-article");
            if (!article) {
                throw new Error("Page article was not found.");
            }
            const markdown = pageMarkdown(article);
            if (!markdown.trim()) {
                throw new Error("Page article is empty.");
            }
            await navigator.clipboard.writeText(markdown);
            report(button, "Markdown copied", true);
        } catch (error) {
            console.error("Copy page as Markdown failed:", error);
            report(button, "Copy failed. Please try again.");
        }
    }

    if ("CommandEvent" in window) {
        document.addEventListener("command", event => {
            if (event.command === "--copy-markdown") {
                copy(event.source);
            }
        }, true);
    } else {
        document.addEventListener("click", event => {
            if (event.defaultPrevented || !(event.target instanceof Element)) {
                return;
            }
            const button = event.target.closest(".copy-markdown-button");
            if (button) {
                copy(button);
            }
        });
    }
})();
