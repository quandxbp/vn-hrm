/** @odoo-module **/

import { Component, onWillStart, onWillUnmount, useExternalListener, useRef, useState } from "@odoo/owl";
import { AutoComplete } from "@web/core/autocomplete/autocomplete";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const POLL = 15000;
const MIN_SECONDS = 5;
const DEFAULT_LENGTH = 300;
const COLORS = 8;

export function clock(seconds) {
    const total = Math.max(0, Math.round(seconds));
    return `${String(Math.floor(total / 60)).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;
}

/** "P2 06:48", "2 6:48" or "06:48" (in `part`) -> {part, seconds}, or null. */
export function parsePosition(text, part) {
    const match = /^\s*(?:p?\s*(\d+)\s+)?(\d{1,3}):([0-5]\d)(?:[.,](\d))?\s*$/i.exec(text || "");
    if (!match) {
        return null;
    }
    return {
        part: match[1] ? Number(match[1]) : part,
        seconds: Number(match[2]) * 60 + Number(match[3]) + (match[4] ? Number(match[4]) / 10 : 0),
    };
}

/**
 * Tách bài Speaking Test: one segment per student on the whole recording (all Drive parts end to end).
 * Times are kept as seconds on that joined timeline here and saved as (part, seconds) pairs.
 */
export class TestSplitEditor extends Component {
    static template = "edu_review_shadow.TestSplitEditor";
    static components = { AutoComplete };
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
        this.notification = useService("notification");
        this.dialog = useService("dialog");
        this.sessionId = this.props.action.params?.session_id || this.props.action.context?.active_id;
        this.video = useRef("video");
        this.timeline = useRef("timeline");
        this.nextKey = 1;
        this.pendingSeek = null;
        this.state = useState({
            loading: true,
            data: null,
            parts: [],
            total: 0,
            segments: [],
            selected: null,
            partIndex: 0,
            time: 0,
            playing: false,
            dirty: false,
            busy: false,
        });
        onWillStart(() => this.load());
        onWillUnmount(() => clearTimeout(this.poller));
        useExternalListener(window, "keydown", this.onKeydown);
        useExternalListener(window, "beforeunload", (ev) => {
            if (this.state.dirty) {
                ev.preventDefault();
                ev.returnValue = "";
            }
        });
    }

    // ------------------------------------------------------------ navigation
    /** The screens opened before this one (the session form, the list...), as Odoo's breadcrumbs. */
    get previousBreadcrumbs() {
        return (this.env.config?.breadcrumbs || []).slice(0, -1).filter((crumb) => crumb && crumb.jsId);
    }

    async goBack(jsId) {
        if (this.state.dirty && !(await this.confirmLeave())) {
            return;
        }
        this.state.dirty = false;
        const target = jsId || this.previousBreadcrumbs.at(-1)?.jsId;
        if (target) {
            return this.actionService.restore(target);
        }
        // Opened from a link or after a reload: there is no screen before, go to the session itself.
        return this.actionService.doAction({
            type: "ir.actions.act_window",
            res_model: "edu.session",
            res_id: this.sessionId,
            views: [[false, "form"]],
        }, { clearBreadcrumbs: true });
    }

    confirmLeave() {
        return new Promise((resolve) => {
            this.dialog.add(ConfirmationDialog, {
                title: "Chưa lưu",
                body: "Các thay đổi chưa lưu sẽ mất. Vẫn quay lại?",
                confirmLabel: "Quay lại, bỏ thay đổi",
                confirm: () => resolve(true),
                cancel: () => resolve(false),
            }, { onClose: () => resolve(false) });
        });
    }

    // ------------------------------------------------------------------ data
    async load() {
        this.apply(await this.orm.call("edu.session", "test_split_data", [[this.sessionId]]));
    }

    apply(data, keepSegments = false) {
        let offset = 0;
        const parts = data.parts.map((part) => {
            const row = { ...part, offset };
            offset += part.duration || 0;
            return row;
        });
        Object.assign(this.state, { data, parts, total: offset, loading: false });
        if (!keepSegments) {
            this.state.segments = data.segments.map((segment) => ({
                key: this.nextKey++,
                id: segment.id,
                video: segment.video,
                locked: Boolean(segment.video && segment.video.locked),
                student_id: segment.student_id,
                student_name: segment.student_name,
                heard_name: segment.heard_name,
                outdated: segment.outdated,
                start: this.toGlobal(segment.start_part, segment.start_seconds),
                end: this.toGlobal(segment.end_part, segment.end_seconds),
            }));
            this.state.dirty = false;
        }
        this.autoLoadProposal();
        this.schedulePoll(data);
    }

    schedulePoll(data) {
        clearTimeout(this.poller);
        if (data.preview.pending || data.proposal.pending || data.videos.pending) {
            this.poller = setTimeout(() => this.refreshPreview(), POLL);
        }
    }

    // ------------------------------------------------------------------ AI proposal
    /** Nothing saved and nothing typed yet: the AI's segments fill the table, unsaved, for giáo vụ to check. */
    autoLoadProposal() {
        const { data } = this.state;
        if (this.proposalShown || !data.proposal.segments.length || data.segments.length || this.state.segments.length
                || this.state.dirty) {
            return;
        }
        this.proposalShown = true;      // once per opening: an empty table saved on purpose stays empty
        this.loadProposal();
        this.notification.add(`AI đề xuất ${data.proposal.segments.length} đoạn. Kiểm tra từng đoạn rồi bấm Lưu.`, {
            type: "info",
        });
    }

    loadProposal() {
        this.state.segments = this.state.data.proposal.segments.map((row) => ({
            key: this.nextKey++,
            student_id: row.student_id,
            student_name: row.student_name,
            heard_name: row.heard_name,
            outdated: false,
            ai: true,
            closed: row.closed,
            start: this.toGlobal(row.start_part, row.start_seconds),
            end: this.toGlobal(row.end_part, row.end_seconds),
        }));
        this.state.selected = null;
        this.state.dirty = true;
    }

    useProposal() {
        this.dialog.add(ConfirmationDialog, {
            title: "Dùng đề xuất AI",
            body: "Bảng hiện tại sẽ được thay bằng các đoạn AI đề xuất (chưa lưu). Các đoạn đã lưu chỉ đổi khi bấm Lưu.",
            confirmLabel: "Dùng đề xuất AI",
            confirm: () => this.loadProposal(),
            cancel: () => {},
        });
    }

    async requestProposal() {
        this.state.busy = true;
        try {
            this.apply(await this.orm.call("edu.session", "test_split_request_proposal", [[this.sessionId]]), true);
        } finally {
            this.state.busy = false;
        }
    }

    // ------------------------------------------------------------------ step 2: one video per student
    async callVideos(method, args = []) {
        this.state.busy = true;
        try {
            this.apply(await this.orm.call("edu.session", method, [[this.sessionId], ...args]));
        } finally {
            this.state.busy = false;
        }
    }

    cutVideos() {
        return this.callVideos("test_split_cut");
    }

    publishVideos() {
        const { videos } = this.state.data;
        this.dialog.add(ConfirmationDialog, {
            title: "Đăng YouTube",
            body: `Đăng ${videos.to_publish} video (${videos.privacy || "theo cấu hình kênh"}) lên kênh `
                + `${videos.channel || "YouTube đã kết nối"}, chung một playlist của buổi này. `
                + "Sau khi đăng, các đoạn này không sửa mốc hay đổi học sinh được nữa. Đã xem lại từng video chưa?",
            confirmLabel: "Đăng YouTube",
            confirm: () => this.callVideos("test_split_publish"),
            cancel: () => {},
        });
    }

    videoAction(segment, action) {
        if (action === "restart") {
            this.dialog.add(ConfirmationDialog, {
                title: "Đăng lại video",
                body: "Chỉ đăng lại khi đã mở kênh YouTube và chắc chắn video này chưa có trên kênh, để tránh trùng video.",
                confirmLabel: "Đã kiểm tra, đăng lại",
                confirm: () => this.callVideos("test_split_video_action", [segment.video.id, action]),
                cancel: () => {},
            });
            return;
        }
        return this.callVideos("test_split_video_action", [segment.video.id, action]);
    }

    videoBadge(video) {
        return {
            cutting: "text-bg-info", cut: "text-bg-secondary", queued: "text-bg-info", uploading: "text-bg-info",
            done: "text-bg-success", failed: "text-bg-danger", uncertain: "text-bg-warning",
        }[video.state] || "text-bg-light";
    }

    async refreshPreview() {
        const data = await this.orm.call("edu.session", "test_split_data", [[this.sessionId]]);
        const durationsChanged = data.parts.some((part, i) => part.duration !== this.state.parts[i]?.duration);
        if (durationsChanged && this.state.dirty) {
            // Keep what giáo vụ is editing; the new durations are used after the next save or reload.
            this.state.data = { ...this.state.data, preview: data.preview, proposal: data.proposal, videos: data.videos };
            this.schedulePoll(data);
            return;
        }
        this.apply(data, !durationsChanged && this.state.dirty);
    }

    async requestPreview() {
        this.state.busy = true;
        try {
            this.apply(await this.orm.call("edu.session", "test_split_request_preview", [[this.sessionId]]), true);
        } finally {
            this.state.busy = false;
        }
    }

    async save() {
        const segments = this.sortedSegments.map((segment) => {
            const start = this.toLocal(segment.start, false);
            const end = this.toLocal(segment.end, true);
            return {
                student_id: segment.student_id || false,
                heard_name: segment.heard_name || "",
                start_part: start.part,
                start_seconds: start.seconds,
                end_part: end.part,
                end_seconds: end.seconds,
            };
        });
        this.state.busy = true;
        try {
            this.apply(await this.orm.call("edu.session", "test_split_save", [[this.sessionId], segments]));
            this.notification.add(`Đã lưu ${segments.length} đoạn.`, { type: "success" });
        } finally {
            this.state.busy = false;
        }
    }

    // ------------------------------------------------------------------ time helpers
    get ready() {
        return this.state.total > 0;
    }

    get currentPart() {
        return this.state.parts[this.state.partIndex];
    }

    get sortedSegments() {
        return [...this.state.segments].sort((a, b) => a.start - b.start);
    }

    toGlobal(number, seconds) {
        const part = this.state.parts.find((p) => p.number === number);
        return part ? part.offset + Math.min(seconds, part.duration || seconds) : 0;
    }

    /** A time exactly on a joint is the end of the earlier part for a segment end, the start of the next otherwise. */
    toLocal(time, isEnd) {
        const parts = this.state.parts;
        for (let i = 0; i < parts.length; i++) {
            const part = parts[i];
            const last = i === parts.length - 1;
            if (time < part.offset + part.duration || last || (isEnd && time <= part.offset + part.duration)) {
                return { part: part.number, seconds: Math.round(Math.max(0, time - part.offset) * 10) / 10 };
            }
        }
        return { part: parts[0].number, seconds: 0 };
    }

    position(time, isEnd = false) {
        if (!this.ready) {
            return "";
        }
        const local = this.toLocal(time, isEnd);
        return `P${local.part} ${clock(local.seconds)}`;
    }

    percent(time) {
        return this.ready ? Math.min(100, Math.max(0, (time / this.state.total) * 100)) : 0;
    }

    timeAt(ev) {
        const rect = this.timeline.el.getBoundingClientRect();
        const ratio = Math.min(1, Math.max(0, (ev.clientX - rect.left) / rect.width));
        return Math.round(ratio * this.state.total);
    }

    neighbours(segment) {
        const sorted = this.sortedSegments;
        const index = sorted.indexOf(segment);
        return {
            low: index > 0 ? sorted[index - 1].end : 0,
            high: index < sorted.length - 1 ? sorted[index + 1].start : this.state.total,
        };
    }

    setEdge(segment, edge, time) {
        if (segment.locked) {
            return;     // on YouTube: its marks stay
        }
        const { low, high } = this.neighbours(segment);
        if (edge === "start") {
            segment.start = Math.round(Math.min(Math.max(time, low), segment.end - MIN_SECONDS) * 10) / 10;
        } else {
            segment.end = Math.round(Math.max(Math.min(time, high), segment.start + MIN_SECONDS) * 10) / 10;
        }
        this.state.dirty = true;
    }

    // ------------------------------------------------------------------ player
    seek(time, play = false) {
        if (!this.ready) {
            return;
        }
        time = Math.min(Math.max(0, time), this.state.total - 0.1);
        const local = this.toLocal(time, false);
        const index = this.state.parts.findIndex((p) => p.number === local.part);
        this.state.time = time;
        const video = this.video.el;
        if (index !== this.state.partIndex || !video) {
            this.pendingSeek = { seconds: local.seconds, play };
            this.state.partIndex = index;
            return;
        }
        video.currentTime = local.seconds;
        if (play) {
            video.play();
        }
    }

    onLoadedMetadata() {
        const video = this.video.el;
        if (this.pendingSeek && video) {
            video.currentTime = this.pendingSeek.seconds;
            if (this.pendingSeek.play) {
                video.play();
            }
            this.pendingSeek = null;
        }
    }

    onTimeUpdate() {
        const video = this.video.el;
        if (video && this.currentPart) {
            this.state.time = this.currentPart.offset + video.currentTime;
        }
    }

    onEnded() {
        if (this.state.partIndex < this.state.parts.length - 1) {
            this.seek(this.state.parts[this.state.partIndex + 1].offset, true);
        }
    }

    togglePlay() {
        const video = this.video.el;
        if (video && this.currentPart?.preview_url) {
            video.paused ? video.play() : video.pause();
        }
    }

    onKeydown(ev) {
        const tag = ev.target.tagName;
        if (["INPUT", "TEXTAREA", "SELECT", "BUTTON"].includes(tag) || ev.target.isContentEditable || !this.ready) {
            return;
        }
        if (ev.key === " ") {
            ev.preventDefault();
            this.togglePlay();
        } else if (ev.key === "ArrowLeft" || ev.key === "ArrowRight") {
            ev.preventDefault();
            this.seek(this.state.time + (ev.key === "ArrowLeft" ? -5 : 5) * (ev.shiftKey ? 6 : 1));
        }
    }

    // ------------------------------------------------------------------ timeline
    onTimelineDown(ev) {
        if (this.ready && ev.button === 0) {
            this.seek(this.timeAt(ev));
        }
    }

    onSegmentDown(ev, segment) {
        this.state.selected = segment.key;
        this.seek(this.timeAt(ev));
    }

    onHandleDown(ev, segment, edge) {
        ev.currentTarget.setPointerCapture(ev.pointerId);
        this.drag = { segment, edge };
        this.state.selected = segment.key;
    }

    onHandleMove(ev) {
        if (this.drag) {
            this.setEdge(this.drag.segment, this.drag.edge, this.timeAt(ev));
        }
    }

    onHandleUp() {
        if (!this.drag) {
            return;
        }
        const { segment, edge } = this.drag;
        this.drag = null;
        // Let giáo vụ hear the cut: from the new start, or the last seconds before the new end.
        this.seek(edge === "start" ? segment.start : Math.max(segment.start, segment.end - 4));
    }

    segmentStyle(segment) {
        const left = this.percent(segment.start);
        return `left:${left}%;width:${Math.max(0.3, this.percent(segment.end) - left)}%`;
    }

    segmentColor(segment) {
        return `o_split_color_${this.sortedSegments.indexOf(segment) % COLORS}`;
    }

    // ------------------------------------------------------------------ list
    addSegment() {
        const start = Math.round(this.state.time);
        const inside = this.state.segments.find((s) => s.start <= start && start < s.end);
        const next = this.sortedSegments.find((s) => s.start > start);
        const end = Math.min(start + DEFAULT_LENGTH, next ? next.start : this.state.total);
        if (inside || end - start < MIN_SECONDS) {
            this.notification.add("Vị trí đang xem đã thuộc một đoạn khác. Hãy tua đến chỗ học sinh mới bắt đầu.", {
                type: "warning",
            });
            return;
        }
        const segment = { key: this.nextKey++, student_id: false, student_name: "", heard_name: "", start, end };
        this.state.segments.push(segment);
        this.state.selected = segment.key;
        this.state.dirty = true;
    }

    removeSegment(segment) {
        if (segment.locked) {
            return;
        }
        this.state.segments = this.state.segments.filter((s) => s !== segment);
        this.state.dirty = true;
    }

    selectSegment(segment) {
        this.state.selected = segment.key;
        this.seek(segment.start);
    }

    setToPlayhead(segment, edge) {
        this.setEdge(segment, edge, this.state.time);
    }

    nudge(segment, edge, delta) {
        this.setEdge(segment, edge, segment[edge] + delta);
    }

    onPositionChange(ev, segment, edge) {
        const current = this.toLocal(segment[edge], edge === "end");
        const parsed = parsePosition(ev.target.value, current.part);
        const part = parsed && this.state.parts.find((p) => p.number === parsed.part);
        if (!part || parsed.seconds > part.duration + 1) {
            this.notification.add("Nhập mốc theo dạng P2 06:48 (phần, phút:giây) trong thời lượng của phần đó.", {
                type: "warning",
            });
        } else {
            this.setEdge(segment, edge, part.offset + Math.min(parsed.seconds, part.duration));
        }
        ev.target.value = this.position(segment[edge], edge === "end");
    }

    playEnd(segment) {
        this.state.selected = segment.key;
        this.seek(Math.max(segment.start, segment.end - 10), true);
    }

    length(segment) {
        return clock(segment.end - segment.start);
    }

    studentSources(segment) {
        return [
            {
                options: async (request) => {
                    let rows;
                    if (!request && this.state.data.students.length) {
                        rows = this.state.data.students.map((s) => [s.id, s.name]);
                    } else {
                        rows = await this.orm.call("edu.student", "name_search", [], { name: request, limit: 8 });
                    }
                    if (!rows.length) {
                        return [{ label: "Không tìm thấy học sinh", unselectable: true }];
                    }
                    // Not `id`: AutoComplete overwrites it with its own option counter (19/12/2026).
                    return rows.map(([id, name]) => ({ label: name, value: id }));
                },
            },
        ];
    }

    onStudentSelect(segment, option) {
        if (segment.locked) {
            return;
        }
        segment.student_id = option.value;
        segment.student_name = option.label;
        this.state.dirty = true;
    }

    onStudentChange(segment, { inputValue }) {
        if (!inputValue.trim() && segment.student_id && !segment.locked) {
            segment.student_id = false;
            segment.student_name = "";
            this.state.dirty = true;
        }
    }

    onHeardChange(ev, segment) {
        segment.heard_name = ev.target.value;
        this.state.dirty = true;
    }

    get uncheckedCount() {
        return this.state.segments.filter((s) => s.ai && !s.closed).length;
    }

    get unnamedCount() {
        return this.state.segments.filter((s) => !s.student_id).length;
    }
}

registry.category("actions").add("edu_test_split_editor", TestSplitEditor);
