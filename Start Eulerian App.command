#!/bin/zsh
set -u

PROJECT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
STREAMLIT_EXECUTABLE="$PROJECT_DIR/.venv/bin/streamlit"
APP_URL="http://localhost:8501"

BROWSER_CANDIDATES=(
    "Safari|com.apple.Safari|/Applications/Safari.app"
    "Safari Technology Preview|com.apple.SafariTechnologyPreview|/Applications/Safari Technology Preview.app"
    "Orion|com.kagi.kagimacOS|/Applications/Orion.app"
    "Brave Browser|com.brave.Browser|/Applications/Brave Browser.app"
    "Google Chrome|com.google.Chrome|/Applications/Google Chrome.app"
    "Firefox|org.mozilla.firefox|/Applications/Firefox.app"
    "Tor Browser|org.torproject.torbrowser|/Applications/Tor Browser.app"
    "Microsoft Edge|com.microsoft.edgemac|/Applications/Microsoft Edge.app"
    "Arc|company.thebrowser.Arc|/Applications/Arc.app"
    "Vivaldi|com.vivaldi.Vivaldi|/Applications/Vivaldi.app"
    "Opera|com.operasoftware.Opera|/Applications/Opera.app"
    "Chromium|org.chromium.Chromium|/Applications/Chromium.app"
    "DuckDuckGo|com.duckduckgo.macos.browser|/Applications/DuckDuckGo.app"
    "Waterfox|net.waterfox.waterfox|/Applications/Waterfox.app"
    "LibreWolf|org.mozilla.librewolf|/Applications/LibreWolf.app"
)
INSTALLED_BROWSER_OPTIONS=()

if [[ ! -x "$STREAMLIT_EXECUTABLE" ]]; then
    echo "The project environment is missing."
    echo "Set up the project once using the instructions in README.md."
    exit 1
fi

for browser_entry in "${BROWSER_CANDIDATES[@]}"; do
    browser_name="${browser_entry%%|*}"
    browser_details="${browser_entry#*|}"
    browser_bundle_id="${browser_details%%|*}"
    browser_application_path="${browser_details#*|}"
    browser_application_name="${browser_application_path:t}"

    if [[ -d "$browser_application_path" || -d "$HOME/Applications/$browser_application_name" ]]; then
        INSTALLED_BROWSER_OPTIONS+=("$browser_name|$browser_bundle_id")
    fi
done

if (( ${#INSTALLED_BROWSER_OPTIONS[@]} == 0 )); then
    /usr/bin/osascript -e 'display alert "Nem található támogatott böngésző" message "Telepíts egy böngészőt, majd indítsd újra az alkalmazást." as critical'
    exit 1
fi

SELECTED_BROWSER_ID="$(/usr/bin/osascript -l JavaScript - "${INSTALLED_BROWSER_OPTIONS[@]}" <<'JAVASCRIPT'
function run(browserOptions) {
    var application = Application.currentApplication();
    application.includeStandardAdditions = true;

    var displayNames = browserOptions.map(function (browserOption) {
        return browserOption.split("|")[0];
    });
    var selectedNames = application.chooseFromList(displayNames, {
        withPrompt: "Válassz egy telepített böngészőt az alkalmazás megnyitásához.",
        defaultItems: [displayNames[0]],
        okButtonName: "Megnyitás",
        cancelButtonName: "Mégse",
        withTitle: "Eulerian Video Change Monitor",
        multipleSelectionsAllowed: false,
        emptySelectionAllowed: false
    });

    if (selectedNames === false || selectedNames.length === 0) {
        return "__CANCELLED__";
    }

    var selectedName = selectedNames[0];
    for (var optionIndex = 0; optionIndex < browserOptions.length; optionIndex += 1) {
        var browserDetails = browserOptions[optionIndex].split("|");
        if (browserDetails[0] === selectedName) {
            return browserDetails[1];
        }
    }
    return "__CANCELLED__";
}
JAVASCRIPT
)" || exit 1

if [[ -z "$SELECTED_BROWSER_ID" || "$SELECTED_BROWSER_ID" == "__CANCELLED__" ]]; then
    echo "Launch cancelled."
    exit 0
fi

cd "$PROJECT_DIR"

if /usr/bin/curl -fsS "$APP_URL/_stcore/health" >/dev/null 2>&1; then
    /usr/bin/open -b "$SELECTED_BROWSER_ID" "$APP_URL"
    exit 0
fi

"$STREAMLIT_EXECUTABLE" run "$PROJECT_DIR/app.py" --server.headless true --server.port 8501 &
STREAMLIT_PID=$!

cleanup() {
    kill "$STREAMLIT_PID" >/dev/null 2>&1 || true
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP

for attempt in {1..60}; do
    if /usr/bin/curl -fsS "$APP_URL/_stcore/health" >/dev/null 2>&1; then
        echo "Opening Eulerian Video Change Monitor in your selected browser."
        /usr/bin/open -b "$SELECTED_BROWSER_ID" "$APP_URL"
        wait "$STREAMLIT_PID"
        exit $?
    fi

    if ! kill -0 "$STREAMLIT_PID" >/dev/null 2>&1; then
        wait "$STREAMLIT_PID"
        exit $?
    fi

    sleep 0.5
done

echo "The app did not become ready within 30 seconds."
exit 1
