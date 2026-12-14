/** @odoo-module **/

import { whenReady } from "@odoo/owl";

function updateLoading(image) {
    if (image.complete) image.removeAttribute("aria-busy");
    else image.setAttribute("aria-busy", "true");
}

function trackImage(image) {
    const sync = () => updateLoading(image);
    image.addEventListener("load", sync);
    image.addEventListener("error", sync);
    sync();
}

// HTTP/2 can otherwise send hundreds of requests to Odoo during fast scrolling.
function thumbnailLoader() {
    const pending = new Set();
    let active = 0;
    function pump() {
        while (pending.size && active < 4) {
            const image = pending.values().next().value;
            pending.delete(image);
            observer?.unobserve(image);
            active++;
            image.onload = image.onerror = () => {
                image.onload = image.onerror = null;
                active--;
                pump();
            };
            image.src = image.dataset.keSrc;
        }
    }
    const observer = window.IntersectionObserver && new IntersectionObserver(entries => {
        for (const entry of entries) {
            if (entry.isIntersecting) pending.add(entry.target);
            else pending.delete(entry.target);
        }
        pump();
    }, {rootMargin: "400px 0px"});
    return image => {
        trackImage(image);
        image.setAttribute("aria-busy", "true");
        if (observer) observer.observe(image);
        else {
            pending.add(image);
            pump();
        }
    };
}

whenReady(() => {
    const page = document.querySelector(".ke-page");
    if (!page) return;
    page.querySelectorAll(".ke-banner > img, .ke-movie img").forEach(trackImage);
    for (const button of page.querySelectorAll("[data-player]")) {
        button.addEventListener("click", () => {
            const player = document.createElement("iframe");
            player.title = button.getAttribute("aria-label");
            player.src = button.dataset.player;
            player.allow = "autoplay; fullscreen; picture-in-picture";
            player.className = "ke-movie";
            button.replaceWith(player);
            player.focus();
        });
    }
    const control = name => page.querySelector('[data-ke="' + name + '"]');
    const url = location.origin + location.pathname;
    const copy = control("copy");
    if (copy) {
        copy.onclick = async () => {
            try {
                await navigator.clipboard.writeText(url);
                copy.textContent = "Đã sao chép";
            } catch {
                window.prompt("Sao chép liên kết", url);
            }
        };
        if (navigator.share) {
            control("share").hidden = false;
            control("share").onclick = () => navigator.share({title: document.title, url})
                .catch(error => { if (error.name !== "AbortError") copy.click(); });
        }
    }

    const dialog = page.querySelector(".ke-lightbox");
    if (!dialog) return;
    const grid = page.querySelector(".ke-grid");
    const watchThumbnail = thumbnailLoader();
    grid.querySelectorAll("img[data-ke-src]").forEach(watchThumbnail);
    const links = [...grid.querySelectorAll("a")];
    const batchSize = links.length;
    const photos = links.map(link => ({
        id: link.id, href: link.href, alt: link.querySelector("img").alt, caption: link.dataset.caption,
    }));
    // Keep navigation across the entire album independent of thumbnail loading.
    for (const [id, alt, caption] of JSON.parse(grid.dataset.more || "[]")) {
        photos.push({id: "anh-" + id, href: grid.dataset.base + id + "/full", alt, caption});
    }
    const more = control("more");
    if (more) {
        const progress = page.querySelector(".ke-progress");
        const updateProgress = () => {
            progress.textContent = "Đã hiển thị " + links.length + " / " + photos.length + " ảnh";
            more.classList.toggle("d-none", links.length >= photos.length);
        };
        updateProgress();
        more.onclick = () => {
            const first = links.length;
            const fragment = document.createDocumentFragment();
            for (const item of photos.slice(first, first + batchSize)) {
                const link = document.createElement("a");
                link.id = item.id;
                link.href = item.href;
                const img = new Image();
                img.alt = item.alt;
                img.decoding = "async";
                img.dataset.keSrc = item.href.replace(/\/full$/, "/small");
                link.append(img);
                links.push(link);
                fragment.append(link);
                watchThumbnail(img);
            }
            grid.append(fragment);
            links[first].focus({preventScroll: true});
            updateProgress();
        };
    }
    const stage = dialog.querySelector(".ke-stage");
    const photo = stage.querySelector("img");
    trackImage(photo);
    const download = dialog.querySelector(".ke-download");
    let current = 0;
    let originalHash;
    function show(index) {
        current = (index + photos.length) % photos.length;
        const item = photos[current];
        stage.classList.remove("ke-zoom");
        photo.src = item.href;
        updateLoading(photo);
        photo.alt = item.alt;
        if (download) download.href = item.href.replace(/\/full$/, "/download");
        dialog.querySelector(".ke-count").textContent = (current + 1) + " / " + photos.length;
        dialog.querySelector(".ke-caption").textContent = item.caption;
        if (!dialog.open) {
            originalHash = location.hash.startsWith("#anh-") ? "#album" : location.hash;
            dialog.showModal();
        }
        history.replaceState(history.state, "", "#" + item.id);
    }
    grid.addEventListener("click", ev => {
        const link = ev.target.closest("a");
        if (!link || ev.ctrlKey || ev.metaKey || ev.shiftKey || !dialog.showModal) return;
        ev.preventDefault();
        show(links.indexOf(link));
    });
    control("prev").onclick = () => show(current - 1);
    control("next").onclick = () => show(current + 1);
    control("close").onclick = () => dialog.close();
    control("zoom").onclick = photo.onclick = () => stage.classList.toggle("ke-zoom");
    dialog.onclose = () => history.replaceState(history.state, "", location.pathname + location.search + originalHash);
    dialog.addEventListener("keydown", ev => {
        if (ev.key === "ArrowLeft") show(current - 1);
        if (ev.key === "ArrowRight") show(current + 1);
    });
    let start;
    stage.addEventListener("touchstart", ev => { start = ev.touches[0]; }, {passive: true});
    stage.addEventListener("touchend", ev => {
        if (!start || stage.classList.contains("ke-zoom")) return;
        const dx = ev.changedTouches[0].clientX - start.clientX;
        const dy = ev.changedTouches[0].clientY - start.clientY;
        if (Math.abs(dx) > Math.max(48, Math.abs(dy))) show(current + (dx > 0 ? -1 : 1));
    });
    const initial = photos.findIndex(item => "#" + item.id === location.hash);
    if (initial >= 0 && dialog.showModal) show(initial);
});
