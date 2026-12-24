#!/usr/bin/env bash
# wait-review.sh <group/project> <mr iid> [max seconds, default 1500]
# Blocks until the MR needs you: a reviewer finished, the pipeline failed, or the MR was merged or closed.
# Exit: 0 something changed (printed), 1 nothing changed in time, 2 usage error or GitLab unreadable (no verdict).
# Start it after your own replies and resolves: both touch the reviewers' notes.
set -uo pipefail

if [[ $# -lt 2 || ! "$2" =~ ^[0-9]+$ || ! "${3:-1500}" =~ ^[0-9]+$ ]]; then
    echo "usage: wait-review.sh <group/project> <mr iid> [max seconds]" >&2
    exit 2
fi
api="projects/${1//\//%2F}/merge_requests/$2"
max=${3:-1500}
poll=${WAIT_REVIEW_POLL:-30}

# One line of JSON: MR state, pipeline, reviewer states, newest reviewer note.
snapshot() {
    local mr reviewers notes
    mr=$(glab api "${api}" 2> /dev/null) || return 1
    reviewers=$(glab api "${api}/reviewers" 2> /dev/null) || return 1
    notes=$(glab api "${api}/notes?per_page=100&order_by=updated_at&sort=desc" 2> /dev/null) || return 1
    jq -cn --argjson m "${mr}" --argjson r "${reviewers}" --argjson n "${notes}" '
    ([$r[].user.username] - [$m.author.username]) as $who
    | [$n[] | select((.system | not) and (.author.username | IN($who[])))] as $own
    | {state: $m.state,
       failed: ($m.head_pipeline.status == "failed"),
       pipeline: ($m.head_pipeline.status // "none"),
       reviewers: ([$r[] | "\(.user.username)=\(.state)"] | sort),
       last_note: ($own[0] // {} | {at: .updated_at, by: .author.username, text: ((.body // "")[0:160])})}' 2> /dev/null
}

# What counts as a change. A running or green pipeline does not.
key() { jq -c '[.state, .failed, .reviewers, .last_note.at]' <<< "$1"; }

base=""
prev=""
errors=0
end=$((SECONDS + max))
while :; do
    if now=$(snapshot) && [[ -n "${now}" ]]; then
        errors=0
        k=$(key "${now}")
        if [[ -z "${base}" ]]; then
            base=${k}
            echo "start: ${now}"
            if ! jq -e '.state == "opened"' <<< "${now}" > /dev/null; then exit 0; fi
        # Same change seen twice: a bot posts its threads one by one, the first is not the whole review.
        elif [[ "${k}" != "${base}" && "${k}" == "${prev}" ]] && ! jq -e '.last_note.text | test("in progress"; "i")' <<< "${now}" > /dev/null; then
            echo "changed: ${now}"
            exit 0
        fi
        prev=${k}
    else
        errors=$((errors + 1))
        if ((errors >= 10)); then
            echo "GitLab unreadable 10 times in a row, no verdict" >&2
            exit 2
        fi
    fi
    if ((SECONDS >= end)); then
        if [[ -z "${base}" ]]; then
            echo "GitLab never answered, no verdict" >&2
            exit 2
        fi
        echo "no change in ${max} s: ${now:-unreadable}"
        exit 1
    fi
    sleep "${poll}"
done
