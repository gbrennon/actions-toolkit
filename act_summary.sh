#!/usr/bin/env bash

# act-summary.sh - Parse act output and extract failure summaries
# Usage:
#   act 2>&1 | tee act.log && act-summary.sh act.log
#   act-summary.sh -d act.log                          # detailed error context
#   act-summary.sh -o report.txt act.log               # write plain-text to file
#   act-summary.sh -d -o report.txt act.log            # detailed output to file

set -euo pipefail

# ---------------------------------------------------------------------------
# Color codes
# ---------------------------------------------------------------------------
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
DIM='\033[2m'
NC='\033[0m'

# ---------------------------------------------------------------------------
# CLI argument parsing
# ---------------------------------------------------------------------------
detailed=false
output_file=""
log_file="-"

usage() {
    cat <<EOF
Usage: act-summary.sh [-d|--detailed] [-o|--output FILE] [logfile]

Parse act workflow output and display a failure summary.

Options:
  -d, --detailed      Show detailed error context for each failed step
  -o, --output FILE   Write plain-text summary to FILE (no ANSI colors)
  -h, --help          Show this help message

If no logfile is given, reads from stdin.
EOF
    exit 0
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        -d|--detailed) detailed=true; shift ;;
        -o|--output)   output_file="$2"; shift 2 ;;
        -h|--help)     usage ;;
        -*)            echo "Unknown flag: $1"; usage ;;
        *)             log_file="$1"; shift ;;
    esac
done

# ---------------------------------------------------------------------------
# Output helper – writes to stdout (colored) and optionally to plain-text file
# ---------------------------------------------------------------------------
output() {
    local text="$1"
    echo -e "$text"
    if [[ -n "$output_file" ]]; then
        # Echo again (to resolve \033 etc into real ESC bytes), then strip them
        echo -e "$text" | sed 's/\x1b\[[0-9;]*m//g' >> "$output_file"
    fi
}

# If output file specified, truncate/create it upfront
if [[ -n "$output_file" ]]; then
    :> "$output_file"
fi

# ---------------------------------------------------------------------------
# Read input into temp file
# ---------------------------------------------------------------------------
tmpfile=$(mktemp)
trap "rm -f $tmpfile" EXIT

if [[ "$log_file" == "-" ]]; then
    cat > "$tmpfile"
else
    if [[ ! -f "$log_file" ]]; then
        echo "Error: file not found: $log_file" >&2
        exit 2
    fi
    cat "$log_file" > "$tmpfile"
fi

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
output "${BLUE}╔══════════════════════════════════════════════════════╗${NC}"
output "${BLUE}║        ACT WORKFLOW EXECUTION SUMMARY                ║${NC}"
output "${BLUE}╚══════════════════════════════════════════════════════╝${NC}"

# ---------------------------------------------------------------------------
# Pass 1 — Parse job results (🏁 lines)
# ---------------------------------------------------------------------------
declare -A job_status
declare -a job_list

while IFS= read -r line; do
    if [[ $line =~ \[([^\]]+)\].*🏁.*Job ]]; then
        job_name="${BASH_REMATCH[1]}"

        if ! [[ " ${job_list[@]} " =~ " $job_name " ]]; then
            job_list+=("$job_name")
        fi

        if [[ $line =~ failed ]]; then
            job_status["$job_name"]="FAILED"
        else
            job_status["$job_name"]="PASSED"
        fi
    fi
done < "$tmpfile"

# Display job status
output "${BLUE}Job Results:${NC}"
if [[ ${#job_list[@]} -gt 0 ]]; then
    for job in "${job_list[@]}"; do
        status="${job_status[$job]:-UNKNOWN}"
        if [[ "$status" == "FAILED" ]]; then
            output "  ${RED}✗ FAILED${NC}  $job"
        elif [[ "$status" == "PASSED" ]]; then
            output "  ${GREEN}✓ PASSED${NC}  $job"
        else
            output "  ${YELLOW}? UNKNOWN${NC} $job"
        fi
    done
else
    output "  ${DIM}(no job outcomes found)${NC}"
fi
output ""

# ---------------------------------------------------------------------------
# Pass 2 — Extract step failures with contextual error descriptions
# ---------------------------------------------------------------------------
output "${YELLOW}Step Failures:${NC}"

step_failures=0
current_job=""
context_buf=()       # sliding window of last N lines
buf_max=40           # keep up to 40 lines of context
pending_failure=""   # non-empty when we just saw a failure, waiting for exitcode

# Storage for detailed output
declare -a fail_jobs
declare -a fail_steps
declare -a fail_descs
declare -a fail_codes
declare -a fail_contexts   # multiline strings (joined with newlines)

while IFS= read -r line; do
    # Maintain sliding context buffer
    context_buf+=("$line")
    if [[ ${#context_buf[@]} -gt $buf_max ]]; then
        context_buf=("${context_buf[@]:1}")
    fi

    # Track current job from [JobName] prefix
    if [[ $line =~ \[([^\]]+)\] ]]; then
        current_job="${BASH_REMATCH[1]}"
    fi

    # If we had a pending failure, look ahead for the exitcode line.
    # It may be separated by set-env/set-output/endgroup boilerplate lines.
    if [[ -n "$pending_failure" ]]; then
        if [[ $line =~ exitcode ]]; then
            code=$(echo "$line" | sed "s/.*exitcode '\([^']*\)'.*/\1/")
            if [[ ${#fail_codes[@]} -gt 0 ]]; then
                fail_codes[-1]="$code"
            fi
            pending_failure=""
            continue
        fi
        # Keep waiting unless we hit a clear step boundary or job change
        if [[ $line =~ ⭐.*Run ]] || [[ $line =~ ✅.*Success ]]; then
            pending_failure=""
        fi
    fi

    # Match failure: ❌  Failure - StepName [duration]
    if [[ $line =~ ❌.*Failure ]]; then
        ((step_failures++)) || true
        step_name=$(echo "$line" | sed 's/.*❌ *Failure - //;s/ \[.*//')

        # Scan context buffer backwards for error output from the same job
        error_lines=()
        for ((i = ${#context_buf[@]} - 2; i >= 0; i--)); do
            cb="${context_buf[$i]}"
            # Only consider lines from the same job
            if ! [[ $cb =~ \[([^\]]+)\] ]]; then
                continue
            fi
            cb_job="${BASH_REMATCH[1]}"
            if [[ "$cb_job" != "$current_job" ]]; then
                break
            fi

            # Stop scanning at previous step boundary (Success or Run marker)
            if [[ $cb =~ ✅.*Success ]] || [[ $cb =~ ⭐.*Run ]]; then
                break
            fi

            # Capture pipe output:   | <message>
            if [[ $cb =~ \| ]]; then
                content=$(echo "$cb" | sed 's/^[^|]*| //')
                # Skip uninteresting boilerplate lines
                [[ -z "$content" ]] && continue
                [[ "$content" =~ ^[[:space:]]*$ ]] && continue
                [[ "$content" =~ ^🐳[[:space:]]*docker ]] && continue
                [[ "$content" =~ ^\[command\] ]] && continue
                [[ "$content" =~ ^Interpreted ]] && continue
                [[ "$content" =~ ^Reading ]] && continue
                [[ "$content" =~ ^Loaded ]] && continue
                [[ "$content" =~ ^Interpreting ]] && continue
                [[ "$content" =~ ^Finished ]] && continue
                [[ "$content" =~ ^Found ]] && continue
                [[ "$content" =~ ^Processed ]] && continue
                [[ "$content" =~ ^Exporting ]] && continue
                [[ "$content" =~ ^Exported ]] && continue
                [[ "$content" =~ ^CodeQL[[:space:]]scanned ]] && continue
                [[ "$content" =~ ^Post-processing ]] && continue
                [[ "$content" =~ ^Adding[[:space:]]fingerprints ]] && continue
                error_lines=("$content" "${error_lines[@]}")
                continue
            fi

            # Capture GitHub Actions ::error:: annotations
            if [[ $cb =~ ::error:: ]]; then
                content=$(echo "$cb" | sed 's/.*::error:://')
                error_lines=("::error:: $content" "${error_lines[@]}")
                continue
            fi

            # Non-interesting line (not pipe, not error, not boundary) — skip and keep scanning
        done

        # Build brief description from error lines
        brief_desc=""
        if [[ ${#error_lines[@]} -gt 0 ]]; then
            # Pick the most relevant line: prefer last non-empty error-ish line
            for ((i = ${#error_lines[@]} - 1; i >= 0; i--)); do
                candidate="${error_lines[$i]}"
                if [[ "$candidate" =~ [Ee]rror|[Ff]atal|[Ff]ail|[Nn]ot[[:space:]][Ff]ound ]]; then
                    brief_desc="$candidate"
                    break
                fi
            done
            [[ -z "$brief_desc" ]] && brief_desc="${error_lines[-1]}"
        fi

        # Store failure data
        fail_jobs+=("$current_job")
        fail_steps+=("$step_name")
        fail_descs+=("$brief_desc")
        fail_codes+=("")
        # Join error_lines with literal newlines for storage
        if [[ ${#error_lines[@]} -gt 0 ]]; then
            fail_contexts+=("$(printf '%s\n' "${error_lines[@]}")")
        else
            fail_contexts+=("")
        fi

        pending_failure="true"
    fi
done < "$tmpfile"

# ---------------------------------------------------------------------------
# Display step failures (brief or detailed)
# ---------------------------------------------------------------------------
if [[ $step_failures -eq 0 ]]; then
    output "  ${DIM}(none)${NC}"
else
    for ((idx = 0; idx < ${#fail_steps[@]}; idx++)); do
        job="${fail_jobs[$idx]}"
        step="${fail_steps[$idx]}"
        desc="${fail_descs[$idx]}"
        code="${fail_codes[$idx]}"
        ctx="${fail_contexts[$idx]}"

        # Build the line
        line="  ${MAGENTA}▸${NC} [${CYAN}$job${NC}] ${RED}$step${NC}"

        # Append exit code if available
        if [[ -n "$code" ]]; then
            line="$line ${DIM}(exit $code)${NC}"
        fi

        output "$line"

        # Brief description line
        if [[ -n "$desc" ]]; then
            output "    ${DIM}└─${NC} ${YELLOW}$desc${NC}"
        fi

        # Detailed mode: show full error context
        if [[ "$detailed" == "true" ]] && [[ -n "$ctx" ]]; then
            while IFS= read -r ctx_line; do
                [[ -z "$ctx_line" ]] && continue
                output "      ${DIM}│${NC} $ctx_line"
            done <<< "$ctx"
            output ""
        fi
    done
fi
output ""

# ---------------------------------------------------------------------------
# Error details — scan for global error patterns (non-step-specific)
# ---------------------------------------------------------------------------
output "${YELLOW}Error Details:${NC}"
error_count=0

declare -a error_patterns=(
    "Unable to clone"
    "failed to read"
    "repository not found"
    "does not exist"
    "The runs.using key"
    "No such file"
    "Error:"
)

# Use a seen set to avoid duplicates from overlapping patterns
declare -A seen_errors

for pattern in "${error_patterns[@]}"; do
    while IFS= read -r line; do
        if [[ -n "$line" ]] && ! [[ "$line" =~ ^[[:space:]]*$ ]]; then
            # Build a key to deduplicate
            err_key=$(echo "$line" | md5sum | cut -d' ' -f1)
            if [[ -z "${seen_errors[$err_key]:-}" ]]; then
                seen_errors[$err_key]=1
                ((error_count++)) || true
                cleaned=$(echo "$line" | sed 's/^\s*//;s/\[.*\] //')
                output "  ${RED}•${NC} $cleaned"
            fi
        fi
    done < <(grep -i "$pattern" "$tmpfile" 2>/dev/null || true)
done

if [[ $error_count -eq 0 ]]; then
    output "  ${DIM}(none)${NC}"
fi
output ""

# ---------------------------------------------------------------------------
# Summary stats
# ---------------------------------------------------------------------------
total_jobs=${#job_list[@]}
passed_jobs=$(printf '%s\n' "${job_status[@]}" | grep -c "^PASSED$" || true)
failed_jobs=$(printf '%s\n' "${job_status[@]}" | grep -c "^FAILED$" || true)

output "${BLUE}Summary:${NC}"
output "  Total Jobs:    $total_jobs"
output "  ${GREEN}Passed:${NC}        $passed_jobs"
output "  ${RED}Failed:${NC}        $failed_jobs"
output "  ${YELLOW}Step Failures:${NC} $step_failures"
output ""

if [[ $failed_jobs -eq 0 ]] && [[ $step_failures -eq 0 ]]; then
    output "${GREEN}✓ All workflows passed!${NC}"
    exit 0
else
    output "${RED}✗ Workflow execution had failures${NC}"
    exit 1
fi
