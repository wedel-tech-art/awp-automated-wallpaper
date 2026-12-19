#!/bin/bash
# preset_cloner.sh - Clone a preset to ALL or SPECIFIC presets
#
# Usage:
#   preset_cloner.sh                                    # Active preset → all others
#   preset_cloner.sh [target]                           # Active preset → specific target
#   preset_cloner.sh --source <name>                    # Specific source → all others
#   preset_cloner.sh --source <name> --target <name>    # Specific source → specific target
#   preset_cloner.sh --source <name> --yes              # Non-interactive (skip prompt)
#
# Flags:
#   --source <name>   Clone from this preset (default: active preset)
#   --target <name>   Clone to this specific preset (default: all others)
#   --yes, -y         Skip the confirmation prompt
#   -h, --help        Show this help
#
# The active preset is ALWAYS skipped as a target (protected from overwrite).
# The source preset is always skipped as a target (no-op).

# ============================================================
# COLORS
# ============================================================
CLR_GREEN="\033[92m"
CLR_CYAN="\033[96m"
CLR_YELLOW="\033[93m"
CLR_RED="\033[91m"
CLR_RESET="\033[0m"

# ============================================================
# NOTIFICATIONS
# ============================================================
notify() {
    local msg="$1"
    local urgency="${2:-normal}"
    if command -v notify-send &> /dev/null; then
        notify-send -u "$urgency" "AWP Preset Cloner" "$msg" 2>/dev/null
    fi
}

# ============================================================
# CONFIG
# ============================================================
AWP_DIR="$HOME/awp"
PRESETS_DIR="$AWP_DIR/presets"
ACTIVE_PRESET=$(cat /dev/shm/awp_active_preset 2>/dev/null)

# ============================================================
# FLAG PARSING
# ============================================================
AUTO_YES=false
SOURCE_PRESET=""
TARGET_PRESET=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --source)
            if [[ -z "$2" ]]; then
                echo "preset_cloner.sh: --source requires a preset name" >&2
                exit 1
            fi
            SOURCE_PRESET="$2"
            shift 2
            ;;
        --target)
            if [[ -z "$2" ]]; then
                echo "preset_cloner.sh: --target requires a preset name" >&2
                exit 1
            fi
            TARGET_PRESET="$2"
            shift 2
            ;;
        --yes|-y)
            AUTO_YES=true
            shift
            ;;
        -h|--help)
            echo "Usage: preset_cloner.sh [--source <name>] [--target <name>] [--yes]"
            echo ""
            echo "  --source <name>   Clone from this preset (default: active preset)"
            echo "  --target <name>   Clone to this preset (default: all others)"
            echo "  --yes, -y         Skip the confirmation prompt"
            echo "  -h, --help        Show this help"
            exit 0
            ;;
        -*)
            echo "preset_cloner.sh: unknown option: $1" >&2
            exit 1
            ;;
        *)
            # Backwards compat: positional arg = target (like before)
            TARGET_PRESET="$1"
            shift
            ;;
    esac
done

# Default source = active preset
if [[ -z "$SOURCE_PRESET" ]]; then
    SOURCE_PRESET="$ACTIVE_PRESET"
fi

# ============================================================
# DETECT ALL PRESETS (AUTO)
# ============================================================
detect_presets() {
    local presets=()
    for dir in "$PRESETS_DIR"/*; do
        if [ -d "$dir" ]; then
            name=$(basename "$dir")
            # ❌ REMOVED: [ "$name" == "TEMPLATE" ] && continue
            # Check if it has a valid INI file
            if [ -f "$dir/$name.ini" ]; then
                presets+=("$name")
            fi
        fi
    done
    echo "${presets[@]}"
}

# ============================================================
# 🆕 SIMPLIFIED GET DESKTOP NAME (no _light handling)
# ============================================================
get_desktop_name() {
    local name="$1"
    # Extract desktop part: everything before the last '-'
    # e.g., qtile_xfce-debian → qtile_xfce
    #       xfce-debian → xfce
    #       cinnamon-debian → cinnamon
    echo "${name%-*}"
}

# ============================================================
# ENFORCE ICON PATHS TO LOGOS/
# ============================================================
enforce_icon_paths() {
    local ini_file="$1"
    
    # Read number of workspaces from INI (fallback to 4)
    local num_ws=$(grep "^workspaces =" "$ini_file" | head -1 | sed 's/.*= //' | tr -d ' ' || echo "4")
    if ! [[ "$num_ws" =~ ^[0-9]+$ ]] || [ "$num_ws" -lt 1 ]; then
        num_ws=4
    fi
    
    # Force ws{N}.png paths (standard format)
    for i in $(seq 1 "$num_ws"); do
        if grep -q "^icon = .*/ws${i}\.png" "$ini_file" 2>/dev/null; then
            sed -i "s|^icon = .*/ws${i}\.png|icon = $HOME/awp/logos/ws${i}.png|" "$ini_file" 2>/dev/null
        fi
    done
}

# ============================================================
# CLONE FUNCTION (Single target)
# ============================================================
clone_to_target() {
    local TARGET="$1"
    local SOURCE="$SOURCE_PRESET"

    # Skip active preset (protected from overwrite)
    if [ "$TARGET" == "$ACTIVE_PRESET" ]; then
        echo -e "${CLR_YELLOW}⏭️  Skipping $TARGET (active — protected)${CLR_RESET}"
        return 1
    fi

    # Skip source (can't clone a preset to itself)
    if [ "$TARGET" == "$SOURCE" ]; then
        echo -e "${CLR_YELLOW}⏭️  Skipping $TARGET (source)${CLR_RESET}"
        return 1
    fi

    SOURCE_DIR="$PRESETS_DIR/$SOURCE"
    TARGET_DIR="$PRESETS_DIR/$TARGET"
    
    # Check if source exists
    if [ ! -d "$SOURCE_DIR" ]; then
        echo -e "${CLR_RED}❌ Source not found: $SOURCE${CLR_RESET}"
        return 1
    fi
    
    echo -e "${CLR_CYAN}📦${CLR_RESET} $SOURCE ${CLR_CYAN}→${CLR_RESET} $TARGET"
    
    # Delete target if exists (fresh clone)
    if [ -d "$TARGET_DIR" ]; then
        rm -rf "$TARGET_DIR"
    fi
    
    # Copy everything
    cp -a "$SOURCE_DIR" "$TARGET_DIR"
    
    # Rename INI
    if [ -f "$TARGET_DIR/$SOURCE.ini" ]; then
        mv "$TARGET_DIR/$SOURCE.ini" "$TARGET_DIR/$TARGET.ini"
    else
        echo -e "  ${CLR_RED}❌${CLR_RESET} Source INI not found!"
        return 1
    fi
    
    # Rename BAK if exists
    if [ -f "$TARGET_DIR/$SOURCE.bak" ]; then
        mv "$TARGET_DIR/$SOURCE.bak" "$TARGET_DIR/$TARGET.bak"
    fi
    
    # 🆕 Get desktop name for target (simplified)
    DESKTOP=$(get_desktop_name "$TARGET")
    
    # Update os_detected
    sed -i "s/os_detected = .*/os_detected = $DESKTOP/" "$TARGET_DIR/$TARGET.ini"
    
    # 🆕 Simplified output - no light special case
    echo -e "  ${CLR_GREEN}✅${CLR_RESET} os_detected → $DESKTOP"
    
    # Enforce icon paths to logos/
    enforce_icon_paths "$TARGET_DIR/$TARGET.ini"
    echo -e "  ${CLR_GREEN}✅${CLR_RESET} icon paths enforced to logos/"
    
    # SESSION_TYPE: wayland if target name contains "wayland", else x11
    if [[ "$TARGET" == *"wayland"* ]]; then
        sed -i 's/session_type = .*/session_type = wayland/' "$TARGET_DIR/$TARGET.ini"
        echo -e "  ${CLR_GREEN}✅${CLR_RESET} session_type = wayland"
    else
        sed -i 's/session_type = .*/session_type = x11/' "$TARGET_DIR/$TARGET.ini"
        echo -e "  ${CLR_GREEN}✅${CLR_RESET} session_type = x11"
    fi
    
    # Update paths
    sed -i "s|/$SOURCE/|/$TARGET/|g" "$TARGET_DIR/$TARGET.ini"
    
    echo -e "  ${CLR_GREEN}✅${CLR_RESET} Clone complete"
    return 0
}

# ============================================================
# MAIN
# ============================================================
echo -e "${CLR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${CLR_RESET}"
echo -e "${CLR_CYAN}   PRESET CLONER - Universal Preset Syncer${CLR_RESET}"
echo -e "${CLR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${CLR_RESET}"
echo ""

# --- Check if we have a usable source ---
if [ -z "$SOURCE_PRESET" ]; then
    echo -e "${CLR_RED}❌ No active preset found and no --source given!${CLR_RESET}"
    echo -e "${CLR_YELLOW}Either run awp_start.sh first, or pass --source <preset>.${CLR_RESET}"
    exit 1
fi

SOURCE_DIR="$PRESETS_DIR/$SOURCE_PRESET"
if [ ! -d "$SOURCE_DIR" ]; then
    echo -e "${CLR_RED}❌ Source preset not found: $SOURCE_PRESET${CLR_RESET}"
    echo ""
    echo -e "${CLR_CYAN}Available presets:${CLR_RESET}"
    for p in $(detect_presets); do
        echo "  - $p"
    done
    exit 1
fi

# Show source (and mark if it's the active preset)
if [ "$SOURCE_PRESET" == "$ACTIVE_PRESET" ]; then
    echo -e "${CLR_GREEN}📦 Source:${CLR_RESET} $SOURCE_PRESET ${CLR_YELLOW}(active)${CLR_RESET}"
else
    echo -e "${CLR_GREEN}📦 Source:${CLR_RESET} $SOURCE_PRESET"
fi
echo ""

# ============================================================
# Check if specific target was provided
# ============================================================
if [ -n "$TARGET_PRESET" ]; then
    TARGET="$TARGET_PRESET"
    notify "Cloning $SOURCE_PRESET → $TARGET" "low"
    echo -e "${CLR_CYAN}🎯 Target:${CLR_RESET} $TARGET (single)"
    echo ""

    # Validate target exists in presets
    if [ ! -d "$PRESETS_DIR/$TARGET" ]; then
        echo -e "${CLR_RED}❌ Target preset not found: $TARGET${CLR_RESET}"
        echo ""
        echo -e "${CLR_CYAN}Available presets:${CLR_RESET}"
        for p in $(detect_presets); do
            echo "  - $p"
        done
        exit 1
    fi

    # Clone single target
    clone_to_target "$TARGET"
    EXIT_CODE=$?

    echo ""
    if [ $EXIT_CODE -eq 0 ]; then
        echo -e "${CLR_GREEN}✅ Clone complete!${CLR_RESET}"
        echo -e "${CLR_CYAN}💡 To switch: awp_start.sh $TARGET${CLR_RESET}"
        notify "Cloned $SOURCE_PRESET → $TARGET" "normal"
    else
        echo -e "${CLR_YELLOW}⚠️  Clone skipped or failed${CLR_RESET}"
        notify "Clone skipped or failed: $TARGET" "normal"
    fi
    exit $EXIT_CODE
fi

# ============================================================
# No target specified → Clone to ALL presets
# ============================================================
notify "Cloning $SOURCE_PRESET → all others" "low"

ALL_PRESETS=($(detect_presets))
TOTAL_PRESETS=${#ALL_PRESETS[@]}

echo -e "${CLR_CYAN}📋 Found ${TOTAL_PRESETS} presets total${CLR_RESET}"
echo -e "${CLR_YELLOW}⚠️  This will OVERWRITE all presets except:${CLR_RESET}"
if [ "$SOURCE_PRESET" != "$ACTIVE_PRESET" ]; then
    echo -e "   - ${CLR_GREEN}$SOURCE_PRESET${CLR_RESET} (source)"
fi
echo -e "   - ${CLR_GREEN}$ACTIVE_PRESET${CLR_RESET} (active — protected)"
echo ""

if [ "$AUTO_YES" = false ]; then
    read -p "Continue? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo -e "${CLR_YELLOW}Cancelled.${CLR_RESET}"
        exit 0
    fi
fi
echo ""

# Clone to each preset
SUCCESS=0
FAILED=0
SKIPPED=0

for TARGET in "${ALL_PRESETS[@]}"; do
    clone_to_target "$TARGET"
    case $? in
        0) SUCCESS=$((SUCCESS + 1)) ;;
        1) SKIPPED=$((SKIPPED + 1)) ;;
        *) FAILED=$((FAILED + 1)) ;;
    esac
    echo ""
done

# ============================================================
# SUMMARY
# ============================================================
echo -e "${CLR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${CLR_RESET}"
echo -e "${CLR_GREEN}✅ DONE!${CLR_RESET}"
echo ""
echo -e "${CLR_CYAN}📊 Summary:${CLR_RESET}"
echo -e "  Source: ${CLR_GREEN}$SOURCE_PRESET${CLR_RESET}"
echo -e "  Cloned successfully: ${CLR_GREEN}$SUCCESS${CLR_RESET}"
echo -e "  Skipped: ${CLR_YELLOW}$SKIPPED${CLR_RESET}"
echo -e "  Failed: ${CLR_RED}$FAILED${CLR_RESET}"
echo ""
echo -e "${CLR_CYAN}💡 All presets now have the same themes and configs!${CLR_RESET}"
echo -e "${CLR_CYAN}   Each keeps its own identity (os_detected, etc.)${CLR_RESET}"

notify "Clone complete: $SUCCESS cloned, $SKIPPED skipped, $FAILED failed" "normal"
