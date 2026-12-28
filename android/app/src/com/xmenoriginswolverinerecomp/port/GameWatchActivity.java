package com.xmenoriginswolverinerecomp.port;

import android.app.Activity;
import android.app.ActivityManager;
import android.app.AlertDialog;
import android.app.ApplicationExitInfo;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.widget.Toast;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.Properties;

import com.xmenoriginswolverinerecomp.port.launcher.Launch;
import port.app.CrashReport;

/** The launcher's crash monitor (port.json: crash_monitor). With it on, GameActivity hands its start to this
 *  activity, which runs in a second process (":crash", see the manifest) for the whole game and starts the game
 *  from there. Android returns here even after a native crash, so it can tell the player why the game stopped:
 *  the host's one-line reason (userdata/PORT_CRASH_FILE), Android's exit reason, and the tails of the renderer's and the game's logs, saved
 *  under userdata/crashes/ and offered for the clipboard. A clean exit goes back to the launcher. */
public final class GameWatchActivity extends Activity {
    static final String EXTRA_WATCHED = "crash.watched", EXTRA_EXIT_CODE = "crash.exitCode";

    private long started;
    private boolean returned, shown;
    private int exitCode;

    /** The launcher's saved choices: it runs in its own process, so they are read from its file. */
    static Properties choices(Context context) {
        Properties values = new Properties();
        try (FileInputStream in = new FileInputStream(new File(context.getFilesDir(), "launcher/choices.properties"))) {
            values.load(in);
        } catch (IOException | IllegalArgumentException unreadable) {
            /* nothing chosen yet */
        }
        return values;
    }

    /** Whether the player turned the crash monitor on in the launcher. */
    static boolean wanted(Context context) {
        String value = choices(context).getProperty("option.crash_monitor", "0");
        return "1".equals(value) || "true".equals(value);
    }

    private File userdata() { return new File(getExternalFilesDir(null), "userdata"); }
    private File session() { return new File(getFilesDir(), "crash-session.txt"); }

    private String language;

    /** The launcher's language (its choice, else the system's). */
    private String say(String english, String russian, String german, String polish) {
        if (language == null) {
            language = choices(this).getProperty("language", "");
            if (language.isEmpty()) language = java.util.Locale.getDefault().getLanguage();
        }
        switch (language) {
            case "ru": case "uk": case "be": return russian;
            case "de": return german;
            case "pl": return polish;
            default: return english;
        }
    }

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        if (state != null) {
            started = state.getLong("started");
            returned = state.getBoolean("returned");
            exitCode = state.getInt("exitCode");
            return;
        }
        try {
            /* A session file left by a previous start: that game ended while this process was gone too. */
            String previous = CrashReport.tail(session(), 128).trim();
            if (!previous.isEmpty()) {
                started = Long.parseLong(previous);
                if (report(false)) return;
            }
            started = System.currentTimeMillis();
            CrashReport.write(session(), Long.toString(started));
            CrashReport.write(new File(userdata(), PortConfig.CRASH_FILE), "");
        } catch (IOException | NumberFormatException error) {
            android.util.Log.e(PortConfig.LOG_TAG, "crash monitor storage", error);
            started = System.currentTimeMillis();
        }
        Intent game = new Intent(this, GameActivity.class);
        if (getIntent().getExtras() != null) game.putExtras(getIntent().getExtras());
        game.putExtra(EXTRA_WATCHED, true);
        startActivityForResult(game, 1);
    }

    @Override protected void onSaveInstanceState(Bundle state) {
        super.onSaveInstanceState(state);
        state.putLong("started", started);
        state.putBoolean("returned", returned);
        state.putInt("exitCode", exitCode);
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != 1) return;
        returned = true;
        exitCode = data != null ? data.getIntExtra(EXTRA_EXIT_CODE, 0) : 0;
        if (result == RESULT_OK && exitCode == 0) { close(); return; }
        /* Android records the exit a moment after the process is gone. */
        new Handler().postDelayed(() -> {
            if (!isFinishing() && !report(true)) close();
        }, 600);
    }

    @Override protected void onResume() {
        super.onResume();
        if (returned && !shown) new Handler().postDelayed(() -> {
            if (!isFinishing() && !shown && !report(true)) close();
        }, 650);
    }

    /** The game process's exit since this session started. */
    private ApplicationExitInfo exitInfo() {
        ActivityManager manager = (ActivityManager) getSystemService(ACTIVITY_SERVICE);
        for (ApplicationExitInfo info : manager.getHistoricalProcessExitReasons(getPackageName(), 0, 16))
            if (getPackageName().equals(info.getProcessName()) && info.getTimestamp() >= started) return info;
        return null;
    }

    private static boolean playerEnded(ApplicationExitInfo info) {
        int reason = info.getReason();
        return reason == ApplicationExitInfo.REASON_USER_REQUESTED || reason == ApplicationExitInfo.REASON_USER_STOPPED
            || reason == ApplicationExitInfo.REASON_PACKAGE_UPDATED || reason == ApplicationExitInfo.REASON_PACKAGE_STATE_CHANGE
            || (reason == ApplicationExitInfo.REASON_EXIT_SELF && info.getStatus() == 0);
    }

    /** Shows why the game stopped; false when it did not crash (nothing to show). */
    private boolean report(boolean stopped) {
        if (shown) return true;
        try {
            String hostReason = CrashReport.tail(new File(userdata(), PortConfig.CRASH_FILE), 8192).trim();
            ApplicationExitInfo info = exitInfo();
            if (CrashReport.clean(hostReason)) return false;
            if (info != null && playerEnded(info) && hostReason.isEmpty() && exitCode == 0) return false;
            if (!stopped && hostReason.isEmpty() && info == null) return false;
            String reason = !hostReason.isEmpty() ? hostReason
                : exitCode != 0 ? say("Game exited with code ", "Игра завершилась с кодом ", "Das Spiel endete mit Code ", "Gra zakończyła się z kodem ") + exitCode
                : info != null ? CrashReport.exitReason(info.getReason(), info.getStatus(), info.getDescription(),
                    say("en", "ru", "en", "en").equals("ru"))
                : say("The game process stopped unexpectedly", "Процесс игры неожиданно завершился",
                      "Der Spielprozess wurde unerwartet beendet", "Proces gry nieoczekiwanie się zakończył");
            String summary = reason + (info != null ? "\nAndroid exit reason: " + info.getReason() + ", status: " + info.getStatus() : "");
            StringBuilder text = new StringBuilder("Wolverine crash report\nTime: ")
                .append(java.time.Instant.now()).append("\nVersion: ")
                .append(getPackageManager().getPackageInfo(getPackageName(), 0).versionName)
                .append("\nDevice: ").append(Build.MANUFACTURER).append(' ').append(Build.MODEL)
                .append("\nAndroid: ").append(Build.VERSION.RELEASE).append(" (API ").append(Build.VERSION.SDK_INT)
                .append(")\nRenderer: ").append(getIntent().getStringExtra(Launch.EXTRA_RENDERER))
                .append("\n\n").append(summary);
            if (info != null) text.append("\nLast PSS (KiB): ").append(info.getPss())
                .append("\nLast RSS (KiB): ").append(info.getRss());
            int beforeLogs = text.length();
            /* The renderer's log names the GPU and its driver. */
            for (String name : new String[] {PortConfig.DXVK_LOG_FILE, PortConfig.LOG_FILE}) {
                text.append("\n\n--- ").append(name).append(" (tail) ---\n");
                try { text.append(CrashReport.tail(new File(userdata(), name), name.equals(PortConfig.LOG_FILE) ? 65536 : 16384)); }
                catch (IOException error) { text.append(error); }
            }
            File saved = new File(userdata(), "crashes/wolverine-" + System.currentTimeMillis() + ".txt");
            if (info != null) try (InputStream trace = info.getTraceInputStream()) {
                if (trace != null) {
                    if (info.getReason() == ApplicationExitInfo.REASON_CRASH_NATIVE) {
                        /* A native tombstone is a protobuf: kept beside the report for triage. */
                        File tombstone = new File(saved.getPath() + ".tombstone.pb");
                        if (!tombstone.getParentFile().isDirectory() && !tombstone.getParentFile().mkdirs())
                            throw new IOException("Cannot create " + tombstone.getParent());
                        ByteArrayOutputStream copy = new ByteArrayOutputStream();
                        byte[] part = new byte[16384];
                        for (int count; (count = trace.read(part)) > 0; ) copy.write(part, 0, count);
                        byte[] dump = copy.toByteArray();
                        java.nio.file.Files.write(tombstone.toPath(), dump);
                        text.insert(beforeLogs, "\n\n--- Backtrace ---\n" + Tombstone.backtrace(dump));
                        text.append("\n\nAndroid native tombstone (protobuf): ").append(tombstone.getAbsolutePath());
                    } else {
                        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
                        byte[] buffer = new byte[4096];
                        while (bytes.size() < 131072) {
                            int count = trace.read(buffer, 0, Math.min(buffer.length, 131072 - bytes.size()));
                            if (count < 0) break;
                            bytes.write(buffer, 0, count);
                        }
                        text.append("\n\n--- Android trace ---\n").append(new String(bytes.toByteArray(), StandardCharsets.UTF_8));
                    }
                }
            } catch (IOException error) { text.append("\nAndroid trace: ").append(error); }
            String report = text.toString();
            CrashReport.write(saved, report);
            retireSession();
            shown = true;
            show(summary + "\n\n" + say("Report saved: ", "Отчёт сохранён: ", "Bericht gespeichert: ", "Raport zapisany: ")
                + saved.getAbsolutePath(), report);
            return true;
        } catch (Exception error) {
            android.util.Log.e(PortConfig.LOG_TAG, "crash report", error);
            if (!stopped) return false;
            shown = true;
            show(error.toString(), error.toString());
            return true;
        }
    }

    private void show(String message, String clip) {
        AlertDialog dialog = new AlertDialog.Builder(this)
            .setTitle(say("The game crashed", "Игра завершилась с ошибкой", "Das Spiel ist abgestürzt", "Gra uległa awarii"))
            .setMessage(message)
            .setPositiveButton(say("Copy to clipboard", "Скопировать в буфер обмена", "In die Zwischenablage kopieren", "Kopiuj do schowka"), null)
            .setNegativeButton(say("Back to the launcher", "В лаунчер", "Zurück zum Launcher", "Wróć do launchera"), (d, which) -> close())
            .setCancelable(false).create();
        dialog.setOnShowListener(d -> dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
            ((ClipboardManager) getSystemService(CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("Wolverine crash report", clip));
            Toast.makeText(this, say("Report copied", "Отчёт скопирован", "Bericht kopiert", "Raport skopiowany"), Toast.LENGTH_SHORT).show();
        }));
        dialog.show();
    }

    private void retireSession() {
        if (session().exists() && !session().delete()) android.util.Log.w(PortConfig.LOG_TAG, "Cannot retire the crash session");
    }

    private void close() {
        retireSession();
        Launch.openLauncher(this, getIntent().getStringExtra(Launch.EXTRA_DISTRIBUTION));
        finish();
    }
}
