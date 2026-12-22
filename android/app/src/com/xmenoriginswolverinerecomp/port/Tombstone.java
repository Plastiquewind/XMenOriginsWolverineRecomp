package com.xmenoriginswolverinerecomp.port;

import java.nio.charset.StandardCharsets;

/** The crashed thread's backtrace out of Android's native tombstone (a protobuf, system/core/debuggerd
 *  tombstone.proto), as text for the crash report: "#0 pc 0x1234 libname.so (function+8)", with the pc relative to
 *  the library, so llvm-symbolizer finds the place in the unstripped library of the same build. The crash journal
 *  has absolute addresses only, which say nothing outside the process that crashed.
 *
 *  Reads the few fields it needs and skips the rest: Tombstone.tid = 6, abort_message = 14, threads = 16 (a map
 *  entry: 1 = tid, 2 = Thread); Thread.name = 2, current_backtrace = 4; BacktraceFrame.rel_pc = 1,
 *  function_name = 4, function_offset = 5, file_name = 6, build_id = 8. */
final class Tombstone {
    private static final int FRAMES = 48;

    private final byte[] data;
    private int at;
    private final int end;
    private int field, wire;
    private long number;        /* the value of a number field, else the length of a byte field */

    private Tombstone(byte[] data, int from, int to) {
        this.data = data;
        at = from;
        end = to;
    }

    /** The backtrace, or why there is none; never throws on a malformed file. */
    static String backtrace(byte[] data) {
        try {
            long tid = -1;
            String abort = "";
            for (Tombstone t = new Tombstone(data, 0, data.length); t.next(); ) {
                if (t.field == 6) tid = t.number;
                if (t.field == 14) abort = "Abort message: " + t.text() + "\n";
            }
            for (Tombstone t = new Tombstone(data, 0, data.length); t.next(); ) {
                if (t.field != 16 || t.wire != 2) continue;
                long key = -1;
                Tombstone thread = null;
                for (Tombstone entry = t.message(); entry.next(); ) {
                    if (entry.field == 1) key = entry.number;
                    if (entry.field == 2) thread = entry.message();
                }
                if (key == tid && thread != null) return abort + thread(thread);
            }
            return abort + "no backtrace of the crashed thread\n";
        } catch (RuntimeException malformed) {
            return "unreadable tombstone: " + malformed + "\n";
        }
    }

    private static String thread(Tombstone thread) {
        StringBuilder text = new StringBuilder();
        String name = "?";
        int count = 0;
        while (thread.next()) {
            if (thread.field == 2) name = thread.text();
            if (thread.field != 4 || count >= FRAMES) continue;
            long pc = 0, offset = 0;
            String function = "", file = "?", build = "";
            for (Tombstone frame = thread.message(); frame.next(); ) {
                switch (frame.field) {
                case 1: pc = frame.number; break;
                case 4: function = frame.text(); break;
                case 5: offset = frame.number; break;
                case 6: file = frame.text(); break;
                case 8: build = frame.text(); break;
                default: break;
                }
            }
            text.append('#').append(count).append(" pc 0x").append(Long.toHexString(pc)).append(' ')
                .append(file.substring(file.lastIndexOf('/') + 1));
            if (!function.isEmpty()) text.append(" (").append(function).append('+').append(offset).append(')');
            if (count == 0 && !build.isEmpty()) text.append(" BuildId ").append(build);
            text.append('\n');
            ++count;
        }
        return "Thread: " + name + "\n" + text;
    }

    /** Moves to the next field; its value is in number, or for bytes is the number bytes before "at". */
    private boolean next() {
        if (at >= end) return false;
        long tag = varint();
        field = (int)(tag >>> 3);
        wire = (int)(tag & 7);
        if (wire == 0) number = varint();
        else if (wire == 1) skip(8);
        else if (wire == 5) skip(4);
        else if (wire == 2) {
            number = varint();
            if (number < 0 || number > end - at) throw new IllegalStateException("length at " + at);
            at += (int)number;
        } else throw new IllegalStateException("wire type " + wire + " at " + at);
        return true;
    }

    private void skip(int size) {
        if (size > end - at) throw new IllegalStateException("end at " + at);
        at += size;
        number = 0;
    }

    private long varint() {
        long value = 0;
        for (int shift = 0; shift < 64; shift += 7) {
            if (at >= end) throw new IllegalStateException("end at " + at);
            byte b = data[at++];
            value |= (long)(b & 127) << shift;
            if (b >= 0) return value;
        }
        throw new IllegalStateException("number at " + at);
    }

    private Tombstone message() {
        if (wire != 2) throw new IllegalStateException("field " + field + " is not a message");
        return new Tombstone(data, at - (int)number, at);
    }

    private String text() { return wire == 2 ? new String(data, at - (int)number, (int)number, StandardCharsets.UTF_8) : ""; }
}
