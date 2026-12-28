# Decision log

Why Heron is built the way it is: 201 decisions, D-01 to D-212, each with its date and its reason. For whoever changes Heron, and
for an AI agent that wants to know why a thing is so before it "improves" it.

> **Append-only.** A decision that is later reversed gets a **new** entry that supersedes the old one;
> the old one stays, so the reasoning is never lost. Number new entries one above the highest here.

## How to use this page

| I want to | Do this |
|---|---|
| know why something is as it is | Pick the subject below, then the entry |
| find one number | Search the page for `## D-59` |
| know whether an entry still counts | Look for **replaced** or **partly replaced** behind it in the index. No mark: no later entry says it replaces it |
| see what is newest | v1.11.0 holds everything up to D-212. Start [right below the index](#d-212---an-offset-goes-to-the-side-it-says-and-every-tool-has-a-row) |
| add a decision | See [Adding an entry](#adding-an-entry) |

**Good to know:**

- The newest are at the top, but the page is not in strict number order: D-01 to D-16 stand in the middle, and a few others are out of
  place. Search, do not scroll.
- 11 numbers have no entry: D-88, D-89, D-101, D-103, D-107, D-109, D-115, D-117, D-119, D-121, D-135. No entry was ever written under them, so nothing is lost. Do not use them now.
- An entry says what was true on its day: tool names, versions and counts in it can be old. What Heron does now is in the code and in the
  [tool catalogue](TOOL-CATALOGUE.md). What was seen working in AutoCAD is only in [NEEDS-CHECKING](NEEDS-CHECKING.md).
- "Ajmal" in an entry is the owner of this project.

## Adding an entry

1. Take the number one above the highest here, and put the entry at the top, right after the index.
2. Say the date, the status, what was decided and why, and what was not chosen.
3. If it replaces an older one, say so in the **new** entry. Leave the old one as it is.
4. Add the number to the index under its subject, and the mark behind the old one.

## The index by subject

| Subject | Entries |
|---|---|
| [The padlocks, Settings and the Windows policy](#the-padlocks-settings-and-the-windows-policy) | 11 |
| [Keep or Discard, erasing, undo](#keep-or-discard-erasing-undo) | 22 |
| [What Heron answers, and wrong or unused options](#what-heron-answers-and-wrong-or-unused-options) | 9 |
| [Connecting, several AutoCADs, one chat at a time](#connecting-several-autocads-one-chat-at-a-time) | 10 |
| [A busy AutoCAD, and the boxes it opens](#a-busy-autocad-and-the-boxes-it-opens) | 14 |
| [How it is built: the server, the plug-in and AutoCAD's own API](#how-it-is-built-the-server-the-plug-in-and-autocads-own-api) | 18 |
| [Commands and AutoLISP typed into AutoCAD](#commands-and-autolisp-typed-into-autocad) | 10 |
| [Drawing: units, the UCS, batches and shapes](#drawing-units-the-ucs-batches-and-shapes) | 20 |
| [Editing and deleting](#editing-and-deleting) | 13 |
| [Finding, counting and reading](#finding-counting-and-reading) | 8 |
| [Layers and the office standard](#layers-and-the-office-standard) | 7 |
| [Text, labels, tables, dimensions and blocks](#text-labels-tables-dimensions-and-blocks) | 13 |
| [Sheets, viewports, previews and PDF](#sheets-viewports-previews-and-pdf) | 24 |
| [3D, sections and flat views](#3d-sections-and-flat-views) | 12 |
| [Lights, materials, camera views and render set-up](#lights-materials-camera-views-and-render-set-up) | 7 |
| [Check lists, notes and the office's files](#check-lists-notes-and-the-offices-files) | 9 |
| [Long jobs, sequences and saved commands](#long-jobs-sequences-and-saved-commands) | 7 |
| [The ribbon, windows, palette and Companion page](#the-ribbon-windows-palette-and-companion-page) | 12 |
| [The setup program, updates and releases](#the-setup-program-updates-and-releases) | 9 |
| [The live checks and the tests](#the-live-checks-and-the-tests) | 17 |
| [The project, its repository, other people's code](#the-project-its-repository-other-peoples-code) | 12 |

An entry can stand under more than one subject. Newest first.

### The padlocks, Settings and the Windows policy

- [D-193](#d-193---the-modeller-can-save-their-own-start-for-the-switches-and-windows-asks-for-an-administrators-yes): The modeller can save their own start for the switches, and Windows asks for an administrator's yes
- [D-170](#d-170---the-settings-window-remembers-its-place-and-nothing-else-and-each-row-says-what-its-switch-really-does): The Settings window remembers its place and nothing else, and each row says what its switch really does
- [D-73](#d-73---autocad-always-starts-disconnected-no-file-can-make-it-connect): AutoCAD always starts disconnected; no file can make it connect
- [D-60](#d-60---a-windows-policy-can-hold-a-padlock-off): A Windows policy can hold a padlock off
- [D-59](#d-59---the-padlocks-live-in-autocads-memory-no-file-can-turn-one-on): The padlocks live in AutoCAD's memory; no file can turn one on (**partly replaced**: "`autoConnect` stays a file setting" replaced by [D-73](#d-73---autocad-always-starts-disconnected-no-file-can-make-it-connect))
- [D-47](#d-47---a-raw-command-or-autolisp-may-not-save-plot-or-export): A raw command or AutoLISP may not save, plot or export
- [D-44](#d-44---the-padlocks-live-in-a-settings-window-the-ribbon-icons-are-herons-brand-set): The padlocks live in a Settings window; the ribbon icons are Heron's brand set
- [D-32](#d-32---a-tool-is-not-a-fragment-but-it-carries-the-same-five-padlocks): A tool is not a fragment, but it carries the same five padlocks
- [D-29](#d-29---a-sequence-spends-the-changes-padlock-and-nothing-more): A sequence spends the Changes padlock and nothing more
- [D-20](#d-20---a-double-click-on-a-ribbon-switch-counts-once): A double-click on a ribbon switch counts once
- [D-16](#d-16---a-broken-padlock-file-means-padlocks-off-banner-on): A broken padlock file means padlocks off, banner on (**partly replaced**: the padlock file read on every call replaced by [D-59](#d-59---the-padlocks-live-in-autocads-memory-no-file-can-turn-one-on))

### Keep or Discard, erasing, undo

- [D-209](#d-209---a-refused-or-empty-change-job-leaves-one-empty-undo-step-it-is-autocads-own-and-there-is-no-lock-without-it): A refused or empty change job leaves one empty undo step: it is AutoCAD's own, and there is no lock without it
- [D-191](#d-191---a-closed-drawing-is-never-read-and-what-the-second-live-round-showed): A closed drawing is never read, and what the second live round showed
- [D-189](#d-189---the-banner-belongs-to-autocads-window-as-in-revit-and-a-look-takes-only-a-read-lock): The banner belongs to AutoCAD's window as in Revit, and a look takes only a read lock
- [D-188](#d-188---what-the-first-live-run-of-the-newest-plug-in-showed-autocads-undo-list-typed-text-and-settings-are-not-what-was-assumed): What the first live run of the newest plug-in showed: AutoCAD's undo list, typed text and settings are not what was assumed
- [D-187](#d-187---the-plug-ins-windows-tell-the-truth-a-keep-question-once-promised-is-asked-and-a-cancelled-close-connects-again): The plug-in's windows tell the truth; a Keep question once promised is asked, and a cancelled close connects again
- [D-184](#d-184---a-stopped-chat-ends-its-job-and-undo-never-takes-the-modellers-work): A stopped chat ends its job, and undo never takes the modeller's work
- [D-179](#d-179---undo-and-check-in-the-drawing-with-the-mark-two-kinds-of-old-polyline-tests-kept-away-from-a-real-autocad): Undo and check in the drawing with the mark; two kinds of old polyline; tests kept away from a real AutoCAD
- [D-177](#d-177---bring-them-back-in-the-right-drawing-a-disconnect-ends-its-job-one-log-for-several-autocads): Bring them back in the right drawing; a disconnect ends its job; one log for several AutoCADs
- [D-162](#d-162---the-count-names-what-it-counted-and-never-says-whose-it-is-one-undo-reason-one-undo-instruction): The count names what it counted and never says whose it is; one undo reason, one undo instruction
- [D-143](#d-143---a-plug-in-job-that-touched-nothing-is-aborted-the-geographic-location-joins-the-transaction-or-is-taken-off-tiled-viewports-stay-a-view-job): A plug-in job that touched nothing is aborted; the geographic location joins the transaction or is taken off; tiled viewports stay a View job
- [D-140](#d-140---a-sequence-with-a-replace-step-and-four-more-write-then-erase-tools-get-the-whole-change-question): A sequence with a replace step, and four more write-then-erase tools, get the whole-change question
- [D-136](#d-136---a-replace-edits-erase-question-undoes-the-whole-change-xref-layers-are-never-made-current): A replace edit's erase question undoes the whole change; xref layers are never made current (**partly replaced**: the box's words replaced by [D-162](#d-162---the-count-names-what-it-counted-and-never-says-whose-it-is-one-undo-reason-one-undo-instruction))
- [D-130](#d-130---the-palettes-undo-takes-the-servers-word-on-the-undo-mark-the-gates-answers-follow-what-the-drawing-holds): The palette's Undo takes the server's word on the UNDO mark; the gate's answers follow what the drawing holds
- [D-124](#d-124---the-activity-palette-shows-select-zoom-and-undo-only-where-they-can-act): The Activity palette shows Select, Zoom and Undo only where they can act
- [D-123](#d-123---the-erase-question-can-be-switched-off-in-settings-it-is-on-at-every-autocad-start): The erase question can be switched off in Settings; it is on at every AutoCAD start
- [D-63](#d-63---any-change-tool-can-run-as-a-dry-run-inside-herons-undo-mark): Any change tool can run as a dry run, inside Heron's UNDO mark
- [D-54](#d-54---undo-herons-last-change-only-when-nothing-else-changed-since): "Undo Heron's last change" only when nothing else changed since
- [D-50](#d-50---the-plug-in-counts-what-a-job-really-did-every-erase-gets-a-human-yes): The plug-in counts what a job really did; every erase gets a human yes (**partly replaced**: the erase question changed by [D-123](#d-123---the-erase-question-can-be-switched-off-in-settings-it-is-on-at-every-autocad-start), for some tools by [D-136](#d-136---a-replace-edits-erase-question-undoes-the-whole-change-xref-layers-are-never-made-current), its words by [D-162](#d-162---the-count-names-what-it-counted-and-never-says-whose-it-is-one-undo-reason-one-undo-instruction))
- [D-34](#d-34---a-read-leaves-no-undo-step-the-plug-in-pauses-undo-recording): A read leaves no undo step: the plug-in pauses undo recording
- [D-18](#d-18---discard-goes-back-to-an-undo-mark-and-only-on-a-clear-answer): Discard goes back to an UNDO mark, and only on a clear answer
- [D-15](#d-15---a-write-autocad-interrupted-is-never-re-run): A write AutoCAD interrupted is never re-run
- [D-03](#d-03---one-tool-call-is-one-undo-group-deletes-need-confirmtrue): One tool call is one undo group; deletes need `confirm=true`

### What Heron answers, and wrong or unused options

- [D-186](#d-186---a-step-that-only-looked-did-not-do-its-work-a-played-job-reads-only-in-its-own-drawing): A step that only looked did not do its work; a played job reads only in its own drawing
- [D-180](#d-180---steps-say-what-they-did-not-use-and-did-not-finish-a-played-job-stays-in-its-drawing): Steps say what they did not use and did not finish; a played job stays in its drawing
- [D-178](#d-178---what-is-not-used-inside-a-list-is-named-and-the-work-is-still-done): What is not used inside a list is named, and the work is still done
- [D-175](#d-175---status-says-what-fits-an-opened-drawing-is-ready-and-a-failure-is-logged-as-one): Status says what fits, an opened drawing is ready, and a failure is logged as one
- [D-172](#d-172---more-reason-words-in-the-gaps-report-added-without-moving-old-ones-2026-12-26-307): More reason words in the gaps report, added without moving old ones (2026-12-26, #307)
- [D-161](#d-161---a-parameter-the-tool-does-not-have-is-refused-never-dropped): A parameter the tool does not have is refused, never dropped
- [D-158](#d-158---a-layer-or-layer-state-a-tool-makes-is-listed-so-the-plain-line-says-done-and-names-it): A layer or layer state a tool makes is listed, so the plain line says DONE and names it
- [D-77](#d-77---quiet-answers-and-a-busy-answer-names-the-command-autocad-is-in): Quiet answers, and a busy answer names the command AutoCAD is in
- [D-62](#d-62---every-change-answers-with-one-plain-line-first): Every change answers with one plain line first

### Connecting, several AutoCADs, one chat at a time

- [D-197](#d-197---a-change-goes-into-the-drawing-heron-checked-or-nowhere): A change goes into the drawing Heron checked, or nowhere
- [D-187](#d-187---the-plug-ins-windows-tell-the-truth-a-keep-question-once-promised-is-asked-and-a-cancelled-close-connects-again): The plug-in's windows tell the truth; a Keep question once promised is asked, and a cancelled close connects again
- [D-177](#d-177---bring-them-back-in-the-right-drawing-a-disconnect-ends-its-job-one-log-for-several-autocads): Bring them back in the right drawing; a disconnect ends its job; one log for several AutoCADs
- [D-165](#d-165---the-one-chat-hold-a-chat-that-is-gone-lets-go-at-once-a-chat-can-let-go-itself-the-refusal-says-how): The one-chat hold: a chat that is gone lets go at once, a chat can let go itself, the refusal says how
- [D-164](#d-164---several-autocads-at-once-each-is-reached-by-its-own-process-and-named-so-the-modeller-can-choose): Several AutoCADs at once: each is reached by its own process, and named so the modeller can choose
- [D-61](#d-61---a-chat-reopened-after-a-restart-keeps-its-hold): A chat reopened after a restart keeps its hold
- [D-51](#d-51---an-emergency-stop-the-modeller-presses-in-autocad): An emergency stop the modeller presses in AutoCAD
- [D-49](#d-49---one-autocad-connected-is-the-one-two-need-a-pick-and-heron-never-moves-on): One AutoCAD connected is the one; two need a pick, and Heron never moves on
- [D-48](#d-48---diagnose-heron-is-a-resource-that-needs-no-autocad): "Diagnose Heron" is a resource that needs no AutoCAD
- [D-17](#d-17---status-always-answers-resources-go-through-the-gate): Status always answers; resources go through the gate (**partly replaced**: its "re-arming rule" replaced by [D-19](#d-19---units-are-checked-before-anything-is-changed-in-a-drawing))

### A busy AutoCAD, and the boxes it opens

- [D-206](#d-206---a-message-with-only-an-ok-button-is-closed-with-it-once-esc-has-failed): A message with only an OK button is closed with it, once Esc has failed
- [D-203](#d-203---a-box-is-looked-for-among-the-windows-when-windows-does-not-name-it): A box is looked for among the windows when Windows does not name it
- [D-153](#d-153---a-get-of-a-member-the-object-lacks-is-asked-about-once-only-after-it-failed-and-answered-at-once-a-busy-one-is-still-asked-again): A get of a member the object lacks is asked about once, only after it failed, and answered at once; a busy one is still asked again
- [D-149](#d-149---a-property-autocad-will-not-set-is-asked-about-once-and-answered-at-once-a-busy-one-is-still-asked-again): A property AutoCAD will not set is asked about once and answered at once; a busy one is still asked again
- [D-142](#d-142---the-dialog-watchs-live-rows-open-their-box-with-autolisps-alert-not-with-open-close-or-purge): The dialog watch's live rows open their box with AutoLISP's alert, not with OPEN, CLOSE or PURGE
- [D-133](#d-133---text-typed-with-sendcommand-refuses-control-characters-run_lisp-asks-for-a-named-box-once-per-job-a-stopped-job-gets-no-expect_dialog): Text typed with SendCommand refuses control characters; run_lisp asks for a named box once per job; a stopped job gets no expect_dialog
- [D-129](#d-129---text-sent-to-autolisp-has-every-control-character-escaped-a-lisp-error-is-answered-at-once): Text sent to AutoLISP has every control character escaped; a LISP error is answered at once
- [D-128](#d-128---every-busy-refusal-in-the-block-table-light-and-copy-tools-is-proven-per-tool-save_viewreplacetrue-never-deletes-a-layouts-view): Every busy refusal in the block, table, light and copy tools is proven per tool; `save_view(replace=true)` never deletes a layout's view
- [D-100](#d-100---a-busy-refusal-goes-up-as-it-is-from-every-except-a-source-test-keeps-it-so): A busy refusal goes up as it is from every `except`; a source test keeps it so
- [D-74](#d-74---a-command-or-expression-may-name-one-button-for-one-box-it-expects): A command or expression may name one button for one box it expects
- [D-66](#d-66---a-box-autocad-opens-during-a-heron-job-is-closed-with-cancel-and-named): A box AutoCAD opens during a Heron job is closed with Cancel and named
- [D-58](#d-58---autocad_run_lisp-waits-through-refused-reads-it-puts-the-variables-back-patiently): autocad_run_lisp waits through refused reads; it puts the variables back patiently
- [D-57](#d-57---a-call-autocad-turns-away-is-asked-again-by-a-message-filter-not-by-re-running-the-tool): A call AutoCAD turns away is asked again by a message filter, not by re-running the tool
- [D-02](#d-02---one-com-worker-thread-retry-on-busy-for-10-s): One COM worker thread, retry on busy for 10 s

### How it is built: the server, the plug-in and AutoCAD's own API

- [D-188](#d-188---what-the-first-live-run-of-the-newest-plug-in-showed-autocads-undo-list-typed-text-and-settings-are-not-what-was-assumed): What the first live run of the newest plug-in showed: AutoCAD's undo list, typed text and settings are not what was assumed
- [D-155](#d-155---release-v190-plug-in-190-server-1110-the-reads-after-181-are-named-for-plug-in-190): Release v1.9.0: plug-in 1.9.0, server 1.11.0; the reads after 1.8.1 are named for plug-in 1.9.0
- [D-151](#d-151---an-extents-preview-in-model-space-measures-the-objects-through-the-plug-in-when-extminextmax-are-stale): An extents preview in model space measures the objects through the plug-in when EXTMIN/EXTMAX are stale
- [D-148](#d-148---attribute-writes-are-made-by-the-plug-in-in-one-transaction-only-the-planned-cells-all-of-them-or-none): Attribute writes are made by the plug-in in one transaction: only the planned cells, all of them or none
- [D-147](#d-147---the-layer-merge-is-read-and-made-by-the-plug-in-one-read-one-transaction-all-of-it-or-none): The layer merge is read and made by the plug-in: one read, one transaction, all of it or none
- [D-145](#d-145---the-standards-checks-object-facts-are-read-by-the-plug-in-in-one-go-the-rules-stay-in-python): The standards check's object facts are read by the plug-in in one go; the rules stay in Python
- [D-138](#d-138---block-attributes-are-read-by-the-plug-in-in-one-go-the-writes-stay-coms-each-block-looked-up-by-handle): Block attributes are read by the plug-in in one go; the writes stay COM's, each block looked up by handle
- [D-134](#d-134---lengths-and-texts-are-read-by-the-plug-in-in-one-go-dressed-as-the-com-objects-they-stand-for): Lengths and texts are read by the plug-in in one go, dressed as the COM objects they stand for
- [D-127](#d-127---block-counts-are-read-by-the-plug-in-in-one-go-every-dynamic-property-value-carries-its-type): Block counts are read by the plug-in in one go; every dynamic property value carries its type
- [D-114](#d-114---a-read-over-the-whole-drawing-may-move-into-the-plug-in-for-speed-com-stays-the-fallback): A read over the whole drawing may move into the plug-in for speed; COM stays the fallback
- [D-98](#d-98---the-plug-in-reports-drawing-events-as-they-happen-a-batch-goes-through-it-in-pieces-up-to-1500-characters): The plug-in reports drawing events as they happen; a batch goes through it in pieces up to 1,500 characters
- [D-41](#d-41---what-was-taken-from-autodesks-adn-devtech-samples-and-how): What was taken from Autodesk's ADN-DevTech samples, and how
- [D-40](#d-40---the-plug-in-does-what-com-has-no-call-for-one-listed-operation-at-a-time): The plug-in does what COM has no call for, one listed operation at a time
- [D-33](#d-33---what-3d-can-and-cannot-be-automated-said-out-loud): What 3D can and cannot be automated, said out loud (**partly replaced**: `autocad_render` was removed, [D-87](#d-87---lights-are-listed-and-switched-by-the-plug-in-the-sun-default-lighting-and-exposure-are-variables))
- [D-22](#d-22---batch-input-goes-through-the-plug-in-with-echo-off): Batch input goes through the plug-in with echo off
- [D-21](#d-21---batch-drawing-sends-expressions-it-never-loads-a-file): Batch drawing sends expressions; it never loads a file
- [D-14](#d-14---the-plug-in-guards-com-draws): The plug-in guards, COM draws
- [D-01](#d-01---python-server-autolisp-for-bulk-work): Python server, AutoLISP for bulk work

### Commands and AutoLISP typed into AutoCAD

- [D-210](#d-210---heron-ends-a-command-that-was-left-waiting-and-types-no-command-for-a-view): Heron ends a command that was left waiting, and types no command for a view
- [D-202](#d-202---one-autolisp-form-never-goes-to-autocad-as-a-line-over-2000-characters): One AutoLISP form never goes to AutoCAD as a line over 2,000 characters
- [D-133](#d-133---text-typed-with-sendcommand-refuses-control-characters-run_lisp-asks-for-a-named-box-once-per-job-a-stopped-job-gets-no-expect_dialog): Text typed with SendCommand refuses control characters; run_lisp asks for a named box once per job; a stopped job gets no expect_dialog
- [D-129](#d-129---text-sent-to-autolisp-has-every-control-character-escaped-a-lisp-error-is-answered-at-once): Text sent to AutoLISP has every control character escaped; a LISP error is answered at once
- [D-106](#d-106---pdf-import-types--pdfimport-with-every-answer-in-one-form-through-autocad_run_lisps-sender): PDF Import types -PDFIMPORT with every answer in one form, through autocad_run_lisp's sender
- [D-76](#d-76---an-undo-sent-as-a-command-is-a-write-long-autolisp-goes-in-pieces-cut-between-forms): An undo sent as a command is a write; long AutoLISP goes in pieces cut between forms
- [D-58](#d-58---autocad_run_lisp-waits-through-refused-reads-it-puts-the-variables-back-patiently): autocad_run_lisp waits through refused reads; it puts the variables back patiently
- [D-47](#d-47---a-raw-command-or-autolisp-may-not-save-plot-or-export): A raw command or AutoLISP may not save, plot or export
- [D-22](#d-22---batch-input-goes-through-the-plug-in-with-echo-off): Batch input goes through the plug-in with echo off
- [D-21](#d-21---batch-drawing-sends-expressions-it-never-loads-a-file): Batch drawing sends expressions; it never loads a file

### Drawing: units, the UCS, batches and shapes

- [D-207](#d-207---what-the-never-run-rows-showed-clouds-were-inside-out-wide-letters-touched-the-dash-and-a-publish-can-leave-autocad-waiting): What the never-run rows showed: clouds were inside out, wide letters touched the dash, and a publish can leave AutoCAD waiting
- [D-204](#d-204---bind-a-double-line-and-the-wipeout-frame-as-autocad-2027-measured-them): Bind, a double line and the wipeout frame, as AutoCAD 2027 measured them
- [D-190](#d-190---the-first-run-of-the-old-check-rows-the-ucs-clash-volumes-and-copies-between-drawings): The first run of the old check rows: the UCS, clash volumes and copies between drawings
- [D-173](#d-173---inside-a-block-its-parts-listed-its-text-found-and-changed-a-material-on-a-layer): Inside a block: its parts listed, its text found and changed; a material on a layer
- [D-160](#d-160---three-defects-from-the-fan-coil-cad-blocks-a-window-preview-in-3d-a-black-section-face-one-block-to-import): Three defects from the fan-coil CAD blocks: a window preview in 3D, a black section face, one block to import
- [D-157](#d-157---fixes-from-the-live-run-of-2026-12-02-where-a-batch-draws-separate-hatch-pieces-a-first-batch-that-never-starts): Fixes from the live run of 2026-12-02: where a batch draws, separate hatch pieces, a first batch that never starts
- [D-156](#d-156---a-wipeout-is-made-by-the-plug-in-never-typed-a-section-planes-setting-autocad-refuses-is-named): A wipeout is made by the plug-in, never typed; a section plane's setting AutoCAD refuses is named
- [D-112](#d-112---a-pyramid-is-autocads-createpyramid-turned-and-placed-a-polysolid-is-built-because-the-api-has-none): A pyramid is AutoCAD's CreatePyramid, turned and placed; a polysolid is built, because the API has none
- [D-110](#d-110---associative-and-path-arrays-are-a-plug-in-operation-checked-against-herons-own-plan-before-they-are-kept): Associative and path arrays are a plug-in operation, checked against Heron's own plan before they are kept
- [D-108](#d-108---construction-lines-regions-donuts-divide-and-measure-com-where-it-has-a-call-herons-maths-where-not): Construction lines, regions, donuts, divide and measure: COM where it has a call, Heron's maths where not
- [D-97](#d-97---arcs-are-cut-in-python-a-multilines-close-and-control-point-splines-go-through-the-plug-in): Arcs are cut in Python; a multiline's Close and control-point splines go through the plug-in
- [D-96](#d-96---every-draw-and-modify-tool-takes-coordsucs-a-flipped-ucs-is-a-mirror-the-batch-fills): Every draw and modify tool takes coords='ucs'; a flipped UCS is a mirror; the batch fills
- [D-38](#d-38---a-wipeout-is-typed-because-automation-cannot-make-one): A wipeout is typed, because Automation cannot make one (**replaced** by [D-156](#d-156---a-wipeout-is-made-by-the-plug-in-never-typed-a-section-planes-setting-autocad-refuses-is-named))
- [D-37](#d-37---ordinates-are-refused-when-the-datum-is-not-the-ucs-origin): Ordinates are refused when the datum is not the UCS origin
- [D-30](#d-30---a-shape-is-a-pure-generator-drawn-through-the-batch-engine): A shape is a pure generator, drawn through the batch engine
- [D-29](#d-29---a-sequence-spends-the-changes-padlock-and-nothing-more): A sequence spends the Changes padlock and nothing more
- [D-27](#d-27---coordinates-are-world-coordinates-and-heron-says-so): Coordinates are world coordinates, and Heron says so
- [D-25](#d-25---the-drafting-rules-ship-inside-heron): The drafting rules ship inside Heron
- [D-24](#d-24---labels-are-leaders-in-ajmals-tld-style-or-multileaders-parts-are-blocks): Labels are leaders in Ajmal's TLD style, or multileaders; parts are blocks
- [D-19](#d-19---units-are-checked-before-anything-is-changed-in-a-drawing): Units are checked before anything is changed in a drawing

### Editing and deleting

- [D-212](#d-212---an-offset-goes-to-the-side-it-says-and-every-tool-has-a-row): An offset goes to the side it says, and every tool has a row
- [D-208](#d-208---what-the-compare-rows-and-the-array-rows-showed-no-associative-array-ever-worked-and-an-ordinate-dimension-reaches-back-to-00): What the compare rows and the array rows showed: no associative array ever worked, and an ordinate dimension reaches back to 0,0
- [D-183](#d-183---deleting-a-layer-touches-only-that-layer-and-an-answer-gives-the-true-reason): Deleting a layer touches only that layer, and an answer gives the true reason
- [D-182](#d-182---a-drawing-tool-changes-the-whole-object-in-its-own-space-or-leaves-it-and-says-why): A drawing tool changes the whole object, in its own space, or leaves it and says why
- [D-174](#d-174---erasing-by-a-rule-counted-first-and-only-at-the-count-that-was-agreed): Erasing by a rule: counted first, and only at the count that was agreed
- [D-147](#d-147---the-layer-merge-is-read-and-made-by-the-plug-in-one-read-one-transaction-all-of-it-or-none): The layer merge is read and made by the plug-in: one read, one transaction, all of it or none
- [D-146](#d-146---overkill-may-rebuild-a-polyline-that-goes-back-over-itself-from-its-own-vertices-when-asked): Overkill may rebuild a polyline that goes back over itself, from its own vertices, when asked
- [D-144](#d-144---lengthen-is-its-own-tool-a-fillet-or-chamfer-takes-a-line-an-arc-or-a-polylines-end): Lengthen is its own tool; a fillet or chamfer takes a line, an arc or a polyline's end
- [D-140](#d-140---a-sequence-with-a-replace-step-and-four-more-write-then-erase-tools-get-the-whole-change-question): A sequence with a replace step, and four more write-then-erase tools, get the whole-change question
- [D-84](#d-84---overkill-is-worked-out-in-python-boundary-underlays-and-clips-by-the-plug-in): Overkill is worked out in Python; boundary, underlays and clips by the plug-in (**partly replaced**: "a polyline is never broken" changed for one case by [D-146](#d-146---overkill-may-rebuild-a-polyline-that-goes-back-over-itself-from-its-own-vertices-when-asked))
- [D-81](#d-81---layer-states-and-annotation-scales-go-through-the-plug-in-isolate-and-merge-are-com): Layer states and annotation scales go through the plug-in; isolate and merge are COM
- [D-79](#d-79---explode-draw-order-match-properties-groups-plain-com-checked-first): Explode, draw order, match properties, groups: plain COM, checked first
- [D-78](#d-78---trim-extend-fillet-chamfer-break-join-and-stretch-are-worked-out-in-python): Trim, extend, fillet, chamfer, break, join and stretch are worked out in Python

### Finding, counting and reading

- [D-185](#d-185---find-text-looks-wherever-words-are-drawn-and-says-where-it-did-not): Find text looks wherever words are drawn, and says where it did not
- [D-173](#d-173---inside-a-block-its-parts-listed-its-text-found-and-changed-a-material-on-a-layer): Inside a block: its parts listed, its text found and changed; a material on a layer
- [D-168](#d-168---finding-and-listing-a-block-by-its-real-name-leaders-with-their-text-answers-that-fit-extents-of-now): Finding and listing: a block by its real name, leaders with their text, answers that fit, extents of now
- [D-138](#d-138---block-attributes-are-read-by-the-plug-in-in-one-go-the-writes-stay-coms-each-block-looked-up-by-handle): Block attributes are read by the plug-in in one go; the writes stay COM's, each block looked up by handle
- [D-134](#d-134---lengths-and-texts-are-read-by-the-plug-in-in-one-go-dressed-as-the-com-objects-they-stand-for): Lengths and texts are read by the plug-in in one go, dressed as the COM objects they stand for
- [D-132](#d-132---select-zoom-show-and-the-keep-question-select-only-drawing-objects-in-the-space-in-front): Select, Zoom, show and the Keep question select only drawing objects in the space in front
- [D-127](#d-127---block-counts-are-read-by-the-plug-in-in-one-go-every-dynamic-property-value-carries-its-type): Block counts are read by the plug-in in one go; every dynamic property value carries its type
- [D-67](#d-67---finding-and-explaining-why-a-job-cannot-run-what-failed-a-question-gets-a-read-tool): Finding and explaining: why a job cannot run, what failed, a question gets a read tool

### Layers and the office standard

- [D-183](#d-183---deleting-a-layer-touches-only-that-layer-and-an-answer-gives-the-true-reason): Deleting a layer touches only that layer, and an answer gives the true reason
- [D-158](#d-158---a-layer-or-layer-state-a-tool-makes-is-listed-so-the-plain-line-says-done-and-names-it): A layer or layer state a tool makes is listed, so the plain line says DONE and names it
- [D-147](#d-147---the-layer-merge-is-read-and-made-by-the-plug-in-one-read-one-transaction-all-of-it-or-none): The layer merge is read and made by the plug-in: one read, one transaction, all of it or none
- [D-139](#d-139---a-symbol-table-name-with-a-control-character-in-it-is-refused-before-anything-reaches-com): A symbol-table name with a control character in it is refused before anything reaches COM
- [D-136](#d-136---a-replace-edits-erase-question-undoes-the-whole-change-xref-layers-are-never-made-current): A replace edit's erase question undoes the whole change; xref layers are never made current (**partly replaced**: the box's words replaced by [D-162](#d-162---the-count-names-what-it-counted-and-never-says-whose-it-is-one-undo-reason-one-undo-instruction))
- [D-120](#d-120---a-layer-standard-is-a-csv-the-office-fills-on-its-own-pc-heron-ships-only-a-generic-example): A layer standard is a CSV the office fills on its own PC; Heron ships only a generic example
- [D-81](#d-81---layer-states-and-annotation-scales-go-through-the-plug-in-isolate-and-merge-are-com): Layer states and annotation scales go through the plug-in; isolate and merge are COM

### Text, labels, tables, dimensions and blocks

- [D-192](#d-192---what-autocad-measured-for-the-rows-that-failed-sizes-and-names-in-its-own-terms): What AutoCAD measured for the rows that failed: sizes and names in its own terms
- [D-185](#d-185---find-text-looks-wherever-words-are-drawn-and-says-where-it-did-not): Find text looks wherever words are drawn, and says where it did not
- [D-173](#d-173---inside-a-block-its-parts-listed-its-text-found-and-changed-a-material-on-a-layer): Inside a block: its parts listed, its text found and changed; a material on a layer
- [D-171](#d-171---a-labels-leader-is-long-enough-for-its-arrow-and-a-table-takes-column-alignment-and-margins): A label's leader is long enough for its arrow, and a table takes column alignment and margins
- [D-148](#d-148---attribute-writes-are-made-by-the-plug-in-in-one-transaction-only-the-planned-cells-all-of-them-or-none): Attribute writes are made by the plug-in in one transaction: only the planned cells, all of them or none
- [D-139](#d-139---a-symbol-table-name-with-a-control-character-in-it-is-refused-before-anything-reaches-com): A symbol-table name with a control character in it is refused before anything reaches COM
- [D-138](#d-138---block-attributes-are-read-by-the-plug-in-in-one-go-the-writes-stay-coms-each-block-looked-up-by-handle): Block attributes are read by the plug-in in one go; the writes stay COM's, each block looked up by handle
- [D-104](#d-104---multileader-and-table-styles-are-made-by-the-plug-in-the-rules-are-in-the-bridge): Multileader and table styles are made by the plug-in; the rules are in the Bridge
- [D-83](#d-83---excel-ranges-as-linked-tables-table-cells-by-address-and-copying-between-open-drawings): Excel ranges as linked tables, table cells by address, and copying between open drawings
- [D-82](#d-82---attribute-definitions-in-make_block-attsync-by-the-plug-in-values-kept-by-tag): Attribute definitions in make_block; ATTSYNC by the plug-in, values kept by tag
- [D-80](#d-80---a-dimension-run-takes-a-named-style-per-dimension-spacing-is-herons-maths-the-break-is-typed): A dimension run takes a named style per dimension; spacing is Heron's maths, the break is typed
- [D-69](#d-69---attributes-go-to-excel-and-back-only-the-cells-the-modeller-changed-are-written): Attributes go to Excel and back; only the cells the modeller changed are written
- [D-24](#d-24---labels-are-leaders-in-ajmals-tld-style-or-multileaders-parts-are-blocks): Labels are leaders in Ajmal's TLD style, or multileaders; parts are blocks

### Sheets, viewports, previews and PDF

- [D-211](#d-211---what-the-older-rows-showed-small-numbers-over-com-a-sheet-left-through-mspace-no-zoom-in-a-locked-viewport-a-pdf-page-as-one-step): What the older rows showed: small numbers over COM, a sheet left through MSpace, no zoom in a locked viewport, a PDF page as one step
- [D-200](#d-200---close-ups-are-cut-from-one-plot-when-the-plotter-has-a-size-big-enough): Close-ups are cut from one plot when the plotter has a size big enough
- [D-199](#d-199---a-viewports-scale-is-the-one-on-paper-also-on-a-sheet-measured-in-inches): A viewport's scale is the one on paper, also on a sheet measured in inches
- [D-192](#d-192---what-autocad-measured-for-the-rows-that-failed-sizes-and-names-in-its-own-terms): What AutoCAD measured for the rows that failed: sizes and names in its own terms
- [D-167](#d-167---a-pdf-published-again-is-made-beside-the-old-one-checked-then-swapped-in): A PDF published again is made beside the old one, checked, then swapped in
- [D-166](#d-166---sheets-a-page-setup-lands-whole-or-not-at-all-a-copied-sheet-is-a-true-copy-and-a-viewport-can-be-changed): Sheets: a page setup lands whole or not at all, a copied sheet is a true copy, and a viewport can be changed
- [D-163](#d-163---the-previews-size-fits-the-drawing-an-empty-answer-is-proven-and-a-sheet-tab-opens-with-no-padlock): The preview's size fits the drawing, an empty answer is proven, and a sheet tab opens with no padlock
- [D-160](#d-160---three-defects-from-the-fan-coil-cad-blocks-a-window-preview-in-3d-a-black-section-face-one-block-to-import): Three defects from the fan-coil CAD blocks: a window preview in 3D, a black section face, one block to import
- [D-154](#d-154---a-sheets-extents-preview-measures-the-sheet-through-the-plug-in-its-own-overall-viewport-left-out): A sheet's extents preview measures the sheet through the plug-in, its own overall viewport left out
- [D-151](#d-151---an-extents-preview-in-model-space-measures-the-objects-through-the-plug-in-when-extminextmax-are-stale): An extents preview in model space measures the objects through the plug-in when EXTMIN/EXTMAX are stale
- [D-150](#d-150---etransmits-packed-copies-point-at-the-files-beside-them-rewritten-by-the-plug-in-in-a-side-database): eTransmit's packed copies point at the files beside them, rewritten by the plug-in in a side database
- [D-141](#d-141---a-sheet-tab-is-read-from-tilemode-and-ctab-a-layouts-scale-is-setcustomscale-a-whole-sheet-preview-brings-its-close-ups): A sheet tab is read from TILEMODE and CTAB; a layout's scale is SetCustomScale; a whole-sheet preview brings its close-ups
- [D-125](#d-125---sheets-follow-the-tab-on-screen-and-are-never-left-turned-a-tab-switch-is-not-an-erase): Sheets follow the tab on screen and are never left turned; a tab switch is not an erase
- [D-111](#d-111---tiled-viewports-and-hyperlinks-are-com-dwf-goes-the-pdf-way-the-geographic-location-is-the-plug-ins-and-shares-the-suns-place): Tiled viewports and hyperlinks are COM; DWF goes the PDF way; the geographic location is the plug-in's and shares the sun's place
- [D-106](#d-106---pdf-import-types--pdfimport-with-every-answer-in-one-form-through-autocad_run_lisps-sender): PDF Import types -PDFIMPORT with every answer in one form, through autocad_run_lisp's sender
- [D-105](#d-105---a-plot-style-table-is-not-made-by-heron-the-net-api-cannot-write-one): A plot style table is not made by Heron: the .NET API cannot write one
- [D-102](#d-102---a-full-sheet-preview-says-what-it-covered-and-can-add-close-ups): A full-sheet preview says what it covered, and can add close-ups (**partly replaced**: the one-picture default changed for a whole sheet by [D-141](#d-141---a-sheet-tab-is-read-from-tilemode-and-ctab-a-layouts-scale-is-setcustomscale-a-whole-sheet-preview-brings-its-close-ups))
- [D-91](#d-91---one-pdf-from-many-drawings-the-list-is-made-in-the-server-each-drawing-is-checked-by-the-plug-in-and-one-problem-stops-the-set): One PDF from many drawings: the list is made in the server, each drawing is checked by the plug-in, and one problem stops the set
- [D-90](#d-90---sheets-and-viewports-are-made-by-the-plug-in-in-net-com-stays-the-fallback-a-drawing-list-is-one-call-and-one-undo-step): Sheets and viewports are made by the plug-in in .NET; COM stays the fallback; a drawing list is one call and one undo step
- [D-85](#d-85---etransmit-is-packed-by-heron-into-one-folder-from-what-autocad-itself-finds): eTransmit is packed by Heron, into one folder, from what AutoCAD itself finds (**partly replaced**: "saved paths are not rewritten" changed by [D-150](#d-150---etransmits-packed-copies-point-at-the-files-beside-them-rewritten-by-the-plug-in-in-a-side-database))
- [D-36](#d-36---a-typed-scale-that-is-a-bare-number-above-1-is-refused-not-guessed): A typed scale that is a bare number above 1 is refused, not guessed
- [D-28](#d-28---drafting-settings-are-a-change-tool-written-from-a-fixed-list): Drafting settings are a Change tool, written from a fixed list
- [D-26](#d-26---lee-macs-ideas-are-rebuilt-as-heron-tools-his-code-never-enters-the-repository): Lee Mac's ideas are rebuilt as Heron tools; his code never enters the repository
- [D-04](#d-04---pdf-export-configures-the-layout-then-plots-with-the-path-only): PDF export configures the layout, then plots with the path only

### 3D, sections and flat views

- [D-201](#d-201---walls-the-map-location-jogged-sections-saved-views-and-split-screens-follow-what-autocad-2027-really-does): Walls, the map location, jogged sections, saved views and split screens follow what AutoCAD 2027 really does
- [D-156](#d-156---a-wipeout-is-made-by-the-plug-in-never-typed-a-section-planes-setting-autocad-refuses-is-named): A wipeout is made by the plug-in, never typed; a section plane's setting AutoCAD refuses is named
- [D-152](#d-152---hidden-lines-in-a-flat-view-are-the-difference-of-two-passes-a-jogged-section-is-laid-out-leg-by-leg): Hidden lines in a flat view are the difference of two passes; a jogged section is laid out leg by leg
- [D-113](#d-113---offset-taper-move-and-delete-faces-imprint-and-separate-are-plug-in-operations-one-face-tool-with-an-action): Offset, taper, move and delete faces, imprint and separate are plug-in operations; one face tool with an action
- [D-112](#d-112---a-pyramid-is-autocads-createpyramid-turned-and-placed-a-polysolid-is-built-because-the-api-has-none): A pyramid is AutoCAD's CreatePyramid, turned and placed; a polysolid is built, because the API has none
- [D-95](#d-95---sections-flat-views-surfaces-meshes-and-the-new-super-hatch-tiles-are-plug-in-operations): Sections, flat views, surfaces, meshes and the new super hatch tiles are plug-in operations
- [D-94](#d-94---a-3d-shape-is-pieces-in-their-own-frames-made-where-com-has-no-doubt-and-then-moved): A 3D shape is pieces in their own frames, made where COM has no doubt and then moved
- [D-40](#d-40---the-plug-in-does-what-com-has-no-call-for-one-listed-operation-at-a-time): The plug-in does what COM has no call for, one listed operation at a time
- [D-39](#d-39---pattern-and-linetype-files-go-in-herons-support-folder-which-goes-on-the-support-path): Pattern and linetype files go in Heron's support folder, which goes on the support path
- [D-35](#d-35---the-visual-style-is-set-with-the-vscurrent-command): The visual style is set with the VSCURRENT command (**partly replaced**: "the style cannot be read back" replaced by [D-86](#d-86---a-camera-view-is-a-saved-view-with-perspective-and-a-lens-the-suns-date-is-set-on-the-viewports-sun-the-visual-style-is-read-back))
- [D-33](#d-33---what-3d-can-and-cannot-be-automated-said-out-loud): What 3D can and cannot be automated, said out loud (**partly replaced**: `autocad_render` was removed, [D-87](#d-87---lights-are-listed-and-switched-by-the-plug-in-the-sun-default-lighting-and-exposure-are-variables))
- [D-31](#d-31---looking-at-a-model-in-3d-is-a-view-tool): Looking at a model in 3D is a View tool (**partly replaced**: how VSCURRENT is written corrected by [D-35](#d-35---the-visual-style-is-set-with-the-vscurrent-command))

### Lights, materials, camera views and render set-up

- [D-198](#d-198---a-camera-view-is-sized-as-autocad-sizes-its-own-and-half-hour-time-zones-get-autocads-codes): A camera view is sized as AutoCAD sizes its own, and half-hour time zones get AutoCAD's codes
- [D-173](#d-173---inside-a-block-its-parts-listed-its-text-found-and-changed-a-material-on-a-layer): Inside a block: its parts listed, its text found and changed; a material on a layer
- [D-169](#d-169---the-suns-angle-is-read-after-the-change-a-light-says-where-it-aims-and-can-be-changed-and-render-quality-is-one-tool): The sun's angle is read after the change, a light says where it aims and can be changed, and render quality is one tool
- [D-87](#d-87---lights-are-listed-and-switched-by-the-plug-in-the-sun-default-lighting-and-exposure-are-variables): Lights are listed and switched by the plug-in; the sun, default lighting and exposure are variables
- [D-86](#d-86---a-camera-view-is-a-saved-view-with-perspective-and-a-lens-the-suns-date-is-set-on-the-viewports-sun-the-visual-style-is-read-back): A camera view is a saved view with perspective and a lens; the sun's date is set on the viewport's sun; the visual style is read back
- [D-46](#d-46---a-textures-real-size-is-written-as-the-map-transforms-diagonal): A texture's real size is written as the map transform's diagonal
- [D-42](#d-42---lights-and-materials-are-made-by-the-plug-in-a-3d-view-is-saved-by-typing--view): Lights and materials are made by the plug-in; a 3D view is saved by typing -VIEW (**partly replaced**: "a texture's size is not set" replaced by [D-46](#d-46---a-textures-real-size-is-written-as-the-map-transforms-diagonal))

### Check lists, notes and the office's files

- [D-145](#d-145---the-standards-checks-object-facts-are-read-by-the-plug-in-in-one-go-the-rules-stay-in-python): The standards check's object facts are read by the plug-in in one go; the rules stay in Python
- [D-120](#d-120---a-layer-standard-is-a-csv-the-office-fills-on-its-own-pc-heron-ships-only-a-generic-example): A layer standard is a CSV the office fills on its own PC; Heron ships only a generic example
- [D-93](#d-93---the-office-check-lists-live-in-a-folder-the-modeller-names-sharing-them-is-its-own-publish-tool): The office check lists live in a folder the modeller names; sharing them is its own Publish tool
- [D-92](#d-92---dxf--dwg-files-are-read-with-autocad-closed-ezdxf-the-oda-converter-standards-compare-with-a-reference-drawing): DXF / DWG files are read with AutoCAD closed (ezdxf, the ODA converter); standards compare with a reference drawing
- [D-70](#d-70---a-folder-of-drawings-is-checked-read-only-one-at-a-time-as-a-view-tool): A folder of drawings is checked read only, one at a time, as a View tool
- [D-65](#d-65---a-check-list-run-is-saved-by-its-own-publish-tool-as-new-files-only): A check list run is saved by its own Publish tool, as new files only
- [D-64](#d-64---check-lists-no-data-office-lists-with-project-changes-pass-is-not-complies): Check lists: NO DATA, office lists with project changes, PASS is not "complies"
- [D-53](#d-53---the-modellers-answers-are-kept-per-project-folder): The modeller's answers are kept per project folder
- [D-52](#d-52---check-lists-are-the-modellers-sentences-on-a-fixed-catalogue): Check lists are the modeller's sentences on a fixed catalogue

### Long jobs, sequences and saved commands

- [D-186](#d-186---a-step-that-only-looked-did-not-do-its-work-a-played-job-reads-only-in-its-own-drawing): A step that only looked did not do its work; a played job reads only in its own drawing
- [D-180](#d-180---steps-say-what-they-did-not-use-and-did-not-finish-a-played-job-stays-in-its-drawing): Steps say what they did not use and did not finish; a played job stays in its drawing
- [D-176](#d-176---a-long-prepared-job-is-played-by-one-tool-each-step-a-real-call-quiet-says-help-once): A long prepared job is played by one tool, each step a real call; quiet says help once
- [D-140](#d-140---a-sequence-with-a-replace-step-and-four-more-write-then-erase-tools-get-the-whole-change-question): A sequence with a replace step, and four more write-then-erase tools, get the whole-change question
- [D-68](#d-68---one-docked-heron-palette-activity-with-undo-by-d-54s-rule-saved-commands-run-by-a-copy-of-the-server): One docked Heron palette: Activity with Undo by D-54's rule, saved commands run by a copy of the server
- [D-55](#d-55---saved-commands-are-sequences-with-named-inputs): Saved commands are sequences with named inputs (**partly replaced**: its last sentence replaced by [D-68](#d-68---one-docked-heron-palette-activity-with-undo-by-d-54s-rule-saved-commands-run-by-a-copy-of-the-server))
- [D-29](#d-29---a-sequence-spends-the-changes-padlock-and-nothing-more): A sequence spends the Changes padlock and nothing more

### The ribbon, windows, palette and Companion page

- [D-191](#d-191---a-closed-drawing-is-never-read-and-what-the-second-live-round-showed): A closed drawing is never read, and what the second live round showed
- [D-189](#d-189---the-banner-belongs-to-autocads-window-as-in-revit-and-a-look-takes-only-a-read-lock): The banner belongs to AutoCAD's window as in Revit, and a look takes only a read lock
- [D-187](#d-187---the-plug-ins-windows-tell-the-truth-a-keep-question-once-promised-is-asked-and-a-cancelled-close-connects-again): The plug-in's windows tell the truth; a Keep question once promised is asked, and a cancelled close connects again
- [D-170](#d-170---the-settings-window-remembers-its-place-and-nothing-else-and-each-row-says-what-its-switch-really-does): The Settings window remembers its place and nothing else, and each row says what its switch really does
- [D-132](#d-132---select-zoom-show-and-the-keep-question-select-only-drawing-objects-in-the-space-in-front): Select, Zoom, show and the Keep question select only drawing objects in the space in front
- [D-130](#d-130---the-palettes-undo-takes-the-servers-word-on-the-undo-mark-the-gates-answers-follow-what-the-drawing-holds): The palette's Undo takes the server's word on the UNDO mark; the gate's answers follow what the drawing holds
- [D-124](#d-124---the-activity-palette-shows-select-zoom-and-undo-only-where-they-can-act): The Activity palette shows Select, Zoom and Undo only where they can act
- [D-71](#d-71---the-companion-page-is-a-file-per-chat-not-a-server): The Companion page is a file per chat, not a server
- [D-68](#d-68---one-docked-heron-palette-activity-with-undo-by-d-54s-rule-saved-commands-run-by-a-copy-of-the-server): One docked Heron palette: Activity with Undo by D-54's rule, saved commands run by a copy of the server
- [D-45](#d-45---every-heron-window-and-the-banner-are-drawn-as-heron-for-revits): Every Heron window and the banner are drawn as Heron for Revit's
- [D-44](#d-44---the-padlocks-live-in-a-settings-window-the-ribbon-icons-are-herons-brand-set): The padlocks live in a Settings window; the ribbon icons are Heron's brand set
- [D-43](#d-43---herons-windows-wear-the-heron-brand-the-release-has-its-own-remove-button): Heron's windows wear the Heron brand; the release has its own Remove button

### The setup program, updates and releases

- [D-194](#d-194---a-release-run-started-by-hand-tries-the-update-from-older-releases): A release run started by hand tries the update from older releases
- [D-181](#d-181---an-installed-heron-runs-checks-for-a-newer-one-and-installs-as-the-source-does-both-versions-rise-together): An installed Heron runs, checks for a newer one and installs as the source does; both versions rise together
- [D-159](#d-159---autocad-2020-gets-its-own-build-net47-against-2020s-reference-r231-only): AutoCAD 2020 gets its own build: net47 against 2020's reference, R23.1 only
- [D-155](#d-155---release-v190-plug-in-190-server-1110-the-reads-after-181-are-named-for-plug-in-190): Release v1.9.0: plug-in 1.9.0, server 1.11.0; the reads after 1.8.1 are named for plug-in 1.9.0
- [D-131](#d-131---only-this-windows-users-autocad-stops-the-setup-checksums-use-lf-the-bundle-has-no-pdb): Only this Windows user's AutoCAD stops the setup; checksums use LF; the bundle has no .pdb
- [D-126](#d-126---the-setup-finds-the-claude-apps-own-claude-code-and-settings-and-never-replaces-an-entry): The setup finds the Claude app's own Claude Code and settings, and never replaces an entry
- [D-99](#d-99---one-setup-program-built-with-inno-setup-signing-ready-behind-secrets-tests-import-their-own-src): One setup program, built with Inno Setup; signing ready behind secrets; tests import their own src
- [D-56](#d-56---the-installer-keeps-the-version-it-replaces-releases-are-built-from-a-tag): The installer keeps the version it replaces; releases are built from a tag
- [D-13](#d-13---autocad-2021-to-2027-three-builds): AutoCAD 2021 to 2027, three builds

### The live checks and the tests

- [D-212](#d-212---an-offset-goes-to-the-side-it-says-and-every-tool-has-a-row): An offset goes to the side it says, and every tool has a row
- [D-211](#d-211---what-the-older-rows-showed-small-numbers-over-com-a-sheet-left-through-mspace-no-zoom-in-a-locked-viewport-a-pdf-page-as-one-step): What the older rows showed: small numbers over COM, a sheet left through MSpace, no zoom in a locked viewport, a PDF page as one step
- [D-208](#d-208---what-the-compare-rows-and-the-array-rows-showed-no-associative-array-ever-worked-and-an-ordinate-dimension-reaches-back-to-00): What the compare rows and the array rows showed: no associative array ever worked, and an ordinate dimension reaches back to 0,0
- [D-207](#d-207---what-the-never-run-rows-showed-clouds-were-inside-out-wide-letters-touched-the-dash-and-a-publish-can-leave-autocad-waiting): What the never-run rows showed: clouds were inside out, wide letters touched the dash, and a publish can leave AutoCAD waiting
- [D-205](#d-205---four-things-autocad-does-by-itself-measured-in-autocad-2027): Four things AutoCAD does by itself, measured in AutoCAD 2027
- [D-196](#d-196---a-preview-puts-back-the-view-that-is-on-the-screen-and-a-refresh-belongs-to-the-change-it-follows): A preview puts back the view that is on the screen, and a refresh belongs to the change it follows
- [D-195](#d-195---a-live-check-leaves-autocad-idle-between-a-save-and-a-close-and-names-the-autocad-it-works-in): A live check leaves AutoCAD idle between a save and a close, and names the AutoCAD it works in
- [D-192](#d-192---what-autocad-measured-for-the-rows-that-failed-sizes-and-names-in-its-own-terms): What AutoCAD measured for the rows that failed: sizes and names in its own terms
- [D-188](#d-188---what-the-first-live-run-of-the-newest-plug-in-showed-autocads-undo-list-typed-text-and-settings-are-not-what-was-assumed): What the first live run of the newest plug-in showed: AutoCAD's undo list, typed text and settings are not what was assumed
- [D-179](#d-179---undo-and-check-in-the-drawing-with-the-mark-two-kinds-of-old-polyline-tests-kept-away-from-a-real-autocad): Undo and check in the drawing with the mark; two kinds of old polyline; tests kept away from a real AutoCAD
- [D-157](#d-157---fixes-from-the-live-run-of-2026-12-02-where-a-batch-draws-separate-hatch-pieces-a-first-batch-that-never-starts): Fixes from the live run of 2026-12-02: where a batch draws, separate hatch pieces, a first batch that never starts
- [D-142](#d-142---the-dialog-watchs-live-rows-open-their-box-with-autolisps-alert-not-with-open-close-or-purge): The dialog watch's live rows open their box with AutoLISP's alert, not with OPEN, CLOSE or PURGE
- [D-137](#d-137---the-runners-seven-suspected-tool-bugs-each-settled-four-fixed-three-not-bugs-a-table-record-made-and-erased-in-one-job-is-no-erase): The runner's seven suspected tool bugs, each settled: four fixed, three not bugs; a table record made and erased in one job is no erase
- [D-118](#d-118---the-live-check-runner-measures-the-later-groups-never-moves-a-padlock-never-answers-a-box): The live-check runner measures the later groups, never moves a padlock, never answers a box
- [D-116](#d-116---what-the-review-of-the-2026-11-21-merges-changed-and-what-it-left-to-issues): What the review of the 2026-11-21 merges changed, and what it left to issues
- [D-75](#d-75---what-a-review-of-the-new-tools-found-and-the-rules-added): What a review of the new tools found, and the rules added
- [D-72](#d-72---the-offline-gates-run-on-linux-with-pywin32-stand-ins-windows-only-tests-skip-saying-why): The offline gates run on Linux with pywin32 stand-ins; Windows-only tests skip, saying why

### The project, its repository, other people's code

- [D-122](#d-122---heron-ai-gets-a-capability-manifest-made-from-the-code-its-registry-is-not-built-yet): Heron AI gets a capability manifest made from the code; its registry is not built yet
- [D-41](#d-41---what-was-taken-from-autodesks-adn-devtech-samples-and-how): What was taken from Autodesk's ADN-DevTech samples, and how
- [D-26](#d-26---lee-macs-ideas-are-rebuilt-as-heron-tools-his-code-never-enters-the-repository): Lee Mac's ideas are rebuilt as Heron tools; his code never enters the repository
- [D-23](#d-23---the-generator-scripts-are-removed): The generator scripts are removed
- [D-12](#d-12---heron-ai-for-autocad-same-family-separate-repository): Heron AI for AutoCAD: same family, separate repository
- [D-11](#d-11---generated-drawings-are-not-kept-in-git): Generated drawings are not kept in git
- [D-10](#d-10---repository-made-public): Repository made public
- [D-09](#d-09---private-github-repository-generated-drawings-included): Private GitHub repository, generated drawings included (**partly replaced**: private replaced by [D-10](#d-10---repository-made-public), drawings kept in git by [D-11](#d-11---generated-drawings-are-not-kept-in-git))
- [D-08](#d-08---revit-enclosure-experiment-archived-not-deleted): Revit enclosure experiment archived, not deleted
- [D-07](#d-07---generator-paths-come-from-generatorspathspy): Generator paths come from `generators/paths.py` (**replaced** by [D-23](#d-23---the-generator-scripts-are-removed))
- [D-06](#d-06---ruff-checks-the-server-not-the-generators): Ruff checks the server, not the generators (**partly replaced**: the generator half replaced by [D-23](#d-23---the-generator-scripts-are-removed))
- [D-05](#d-05---repository-laid-out-in-parts-like-heron-ai): Repository laid out in parts, like Heron AI

---

## D-212 - An offset goes to the side it says, and every tool has a row

**Decided:** 2026-12-27, from group CN: 17 tools had never been proven in AutoCAD by a row (#481). **Status:** in force. Measured in AutoCAD 2027.

- **AutoCAD's COM `Offset` counts sides in two ways.** A positive distance goes to the left of a line, but to the right of a polyline and a spline. A circle, an
  arc and an ellipse grow. So an outline drawn counter-clockwise grew and one drawn clockwise shrank, though the tool said "outwards".
- **Heron keeps its own promise and turns the sign where AutoCAD needs it:** plus is left of the way it was drawn, and bigger when it is closed. The words
  were clear and the result was wrong, so the result was changed, not the words. The changelog says it to whoever had turned the sign.
- **An outline whose last point lies on its first counts as closed.** A polyline in a plane turned upside down is seen from above.
- **A regen is wrapped in one undo mark.** A bare `Regen` over COM left two empty undo steps, inside a mark it leaves one, as AutoCAD's own REGEN does.
- **The help is tested against the tools' real inputs** (`tests/test_help_names_real_inputs.py`): a chat copies a name out of an example.
- **The offline test of these rows replays what AutoCAD answered** (`tests/recordings/everyday.json`), and changes each value the row reads, one at a time.
  Four rows were too lenient that way, and were made stricter.

## D-211 - What the older rows showed: small numbers over COM, a sheet left through MSpace, no zoom in a locked viewport, a PDF page as one step

**Decided:** 2026-12-27, from the rows never run before (#470 to #478). **Status:** in force. Each point was measured in AutoCAD 2027 in a scratch drawing.

- **`CVPORT 1` is refused over COM.** Heron leaves a viewport through the drawing's own `MSpace`, looks whether it is out, and draws nothing when it is not (#470).
- **`PDFIMPORTMODE` and `PDFIMPORTFILTER` take only a 16-bit number over COM.** A variable is asked again with the small number when the first one is refused.
  `autocad_import_pdf` could never run in AutoCAD 2027 before (#471).
- **One job is one undo step, with the settings it needs.** AutoCAD keeps a variable written by a program as a step of its own. After an AutoLISP job the first
  Ctrl+Z left the running snaps off, after a typed command FILEDIA and ATTDIA at 0, and after a PDF page the page stayed (#475, #476). Now the settings go
  in and come back inside the job's own group. A group inside another one joins it, since AutoCAD ends the outer one when an inner one opens.
- **`-PDFIMPORT` takes the point in the UCS and the angle in the world.** So the point is turned into the UCS, and the angle is not (#475).
- **A lock on a viewport stops the wheel, not a zoom from a program.** Such a zoom changed the sheet's scale. `autocad_zoom` and `autocad_set_3d_view` are
  refused there. `autocad_save_view`, `autocad_show` and the palette's Show do their work and leave the zoom out (#472).
- **A sheet is drawn again after its paper changes.** AutoCAD went on showing the old paper until a regen (#475).
- **`Hyperlinks.Add` writes its third value over the description,** an empty one too. An empty place is left out, and the description is set after (#473).
- **A font AutoCAD does not find is looked for in Windows' Fonts folder** before a pack calls it missing (#474).
- **AutoCAD takes a picture's new path and raises an error all the same,** when there is no picture at it yet. A pack's drawings kept their old paths by that.
  The plug-in reads the path back and goes on when it is right (#478).
- **A nested xref is in the drawing's own list too,** and COM does not say whether it is attached there. The tree counts it once and names what carries it (#478).
- **A picture in a clipped block is clipped to the rectangle round the outline,** AutoCAD's own rule. So a super hatch gives each picture
  the outline crosses a clip of its own, leaves out the ones wholly outside, and puts no clip on the block: with one, AutoCAD plotted the pictures along its
  left edge black. Seen in a plot of what the plug-in's code made in the console engine. With an older plug-in the answer says what shows (#477).
- **AutoCAD puts no undo step down for a split of the Model tab** made over COM. The answer says so, and names `layout='one'`. The split was not changed to a
  typed command, since typed commands can wait (D-210).
- **An erased array leaves its hidden block, and that keeps the layer.** Heron says that a purge of blocks frees it, and does not purge by itself: a purge takes
  every unused block of the drawing.

## D-210 - Heron ends a command that was left waiting, and types no command for a view

**Decided:** 2026-12-27, after the owner had to click in AutoCAD during the night's checks: "If you use like that, it will stuck. So autonomous will not
work" (#468). **Status:** in force; changes D-129's answer for code that waits for a click. Measured in AutoCAD 2027.

- **What was seen.** AutoCAD's `SendCommand` does not come back while the typed command waits. AutoCAD then refuses every other call, so the answer
  `command_active: true` was never reached, and its advice ("send the rest, or Esc") could not work. A `(getpoint)` in AutoLISP waits the same way.
- **What Heron does.** A thread beside each typed command looks at it after 3 s, then each second (`core/left_open.py`). It asks the plug-in for a small read.
  The plug-in does one only when AutoCAD is idle, and inside a command that is so only while it waits for somebody. Two answers in a row, in the same
  command: Heron types Esc through the plug-in, and says which command it ended. AutoLISP that worked for 6 s answered no look and ran to its end.
- **After the Esc comes `(princ)`.** The plug-in types an Enter after each line, and a lone Enter would start the last command again.
- **`wait_for_modeller=true`** on `autocad_send_command` and `autocad_run_lisp`: for a command where the modeller was asked to click or type. Then nothing is ended.
- **No tool types `-VIEW` any more.** The plug-in saves the view on screen (`save_screen_view`). With a plug-in that does not have it, the view is made over COM, which
  knows no perspective and no twist: those two are refused, never saved wrong. `autocad_zoom(mode='view')` goes back to a saved view, a camera too.
  The advice for `VIEW` names these tools. A typed `-VIEW` still works, for what no tool does, such as deleting a view.
- **Not covered:** without the plug-in (`--no-bridge`), and `VSCURRENT` in `autocad_set_3d_view`, a View job that may not type. Its answers are fixed words.

## D-209 - A refused or empty change job leaves one empty undo step: it is AutoCAD's own, and there is no lock without it

**Decided:** 2026-12-27, from live row H4 (#263). **Status:** in force; answers the part of #80 and D-143 that was not known. Measured in AutoCAD 2027's
console engine: a line, then a job that keeps nothing, then `U`.

- **Every lock for writing leaves one step**, with nothing written too: `Write`, `AutoWrite`, `ProtectedAutoWrite` and `ExclusiveWrite`, with or without a
  command name, also one that starts with `#`. Only a `Read` lock leaves none, and nothing can be written under it.
- **An empty undo group of the server leaves one too:** one step for each group, also when only a value already there was written. A lone `UNDO _Mark` costs one
  press too. Opening the group only at the first real write would cure it, but each of about 60 tools would have to tell of its first write. Not built.
- **So it stays a known limit** (26): one more Ctrl+Z. The drawing itself is as it was. Row H4 now counts the presses and allows that one.
- **Never switch undo recording off round a job that may write.** The abort needs it: with recording off, the line of the aborted transaction **stayed in
  the drawing**. Heron pauses recording for reads only, and no read of its own writes.
- **Not done:** trying each change under a `Read` lock first, so that a job refused before its first write leaves no step. It would run every check twice, for
  one key press.

## D-208 - What the compare rows and the array rows showed: no associative array ever worked, and an ordinate dimension reaches back to 0,0

**Decided:** 2026-12-27, from live rows AQ1 to AQ4 and BG7 (#465), BI3 (#466), and the rows that compare the plug-in's answer with COM's (AS, AU, BB, BE, BI, BJ, BK).
**Status:** in force; answers what D-110 left open. The array behaviour was measured with Heron's own code in AutoCAD 2027's console engine, not yet in an AutoCAD window.

- **AutoCAD builds a grid or a ring round 0,0**, and a path array on its path. So Heron moves a grid to the objects and a ring to its centre. The base
  point is the objects' own point for all three.
- **`CreateArray` copies the objects and leaves them where they were.** The ARRAY command takes them in. Heron now takes the originals out in the same step,
  so one Ctrl+Z brings them back. One on a locked layer is refused before anything is made.
- **A path divided by a count refuses a spacing**, even its own (`NotApplicable`). Heron gives the spacing only when it was asked for.
- **Items that must not follow the path were all turned to its start.** Heron turns the objects back by that much first, so they come out as drawn.
- **An ordinate dimension's box reaches back to where it measures from**, mostly 0,0. So the overlap check found it on top of nearly every other
  dimension. It is now left out of that check and counted. The answer is then "not decided", never a pass.
- **For whoever writes a check.** A union moves a solid's own colour onto its faces, and the solid reads ByLayer. A selection over COM leaves an undo step, a
  read by the plug-in none. Areas added up in another order differ in the 16th digit.

## D-207 - What the never-run rows showed: clouds were inside out, wide letters touched the dash, and a publish can leave AutoCAD waiting

**Decided:** 2026-12-27, from live rows E21 (#461), G11 (#462), AF15 (#463), K1 and K13. **Status:** in force. What was wrong was measured in AutoCAD 2027.
Which fixes were seen working there is in the rows.

- **Every revision cloud was drawn inside out.** A positive bulge puts the arc on the right of the way the line runs, so an anticlockwise boundary needs
  a positive one. Heron had it the other way round, for both directions. The old test pinned the sign, not the shape. It now measures where the arcs are, and
  row E20 measures the area too.
- **The gap for a linetype's text is the letters' own width in Arial**, and never less than 0.9 x the height for each letter. Four letters such as CHWS
  need 1.07 each. The widths are Arial's, the font of AutoCAD's metric template. Another wide font still needs `text_width`.
- **A publish can leave AutoCAD waiting for input**, as a trace does (D-205). It does not happen each time. So `autocad_publish_pdf` types the same
  harmless line, `(princ)`, when AutoCAD's publish has ended or refused. It types nothing when the publish may still run.
- **Two things for whoever writes a check.** A light handed out over COM leaves two undo steps of AutoCAD's own, so read it after the Ctrl+Z. A view's
  name may hold spaces, so end it with Enter: after a space `-VIEW` keeps waiting.

## D-206 - A message with only an OK button is closed with it, once Esc has failed

**Decided:** 2026-12-27, from live row K4. **Status:** in force; changes one point of D-66 ("never OK"). The box was seen in AutoCAD 2027, and the
presses were measured on Windows' own test boxes. The fix is tested offline only.

- **What was wrong:** the newer Windows boxes (task dialogs) give their buttons no number: each reads 0. Heron pressed Cancel and No by their
  number, so on such a box the press reached nothing. The box stayed open and the job waited for a person.
- **Now** a button without a number is pressed by its own window.
- **A message with only OK** ("Lighting - Non-photometric lights") takes neither Esc nor its cross. Heron still tries Esc first. When the box
  is open 2 seconds later, and its one and only button is OK or Close, Heron presses that button, once, and says so.
- **Never for a question.** With a second button of any kind, even a tick box Heron can see, or with another word such as Yes or Save, the box is left open as before.
- **Why this is allowed:** such a box asks nothing. OK is its only way out, for a person too.

## D-205 - Four things AutoCAD does by itself, measured in AutoCAD 2027

**Decided:** 2026-12-27, from live rows AD8 (#457), AQ12, BW3 and AC12. **Status:** in force. The first two fixes were seen working in AutoCAD
2027. The third needs a new plug-in and is tested offline only.

- **A trace leaves AutoCAD waiting for input.** After AutoCAD's own `TraceBoundary`, the next job of the plug-in left AutoCAD "not idle" for every other
  program until somebody typed. So `autocad_trace_boundary` types one harmless line, `(princ)`, after each trace. It leaves no undo step. The server does it, so
  it helps with an older plug-in too.
- **Placing a drawing on the map can move the sun.** AutoCAD put it at 40.8, 75 for a drawing in Kochi. The sun's place is now read again after the
  drawing is placed, and set right. `moved` tells whether it ended somewhere other than where it began.
- **A distant light keeps its place and its target, not its direction.** The direction is neither saved in the drawing nor undone by Ctrl+Z.
  Heron now reads the way from the place to the target.
- **A cell of a table linked to Excel reads as locked,** not as linked. So the refusal names both ways out.

## D-204 - Bind, a double line and the wipeout frame, as AutoCAD 2027 measured them

**Decided:** 2026-12-27, from live rows G3, G4, G6 and G9 (#456). **Status:** in force. The behaviour was measured in AutoCAD 2027, and the
fixes were seen working there.

- **`Bind(True)` merges, `Bind(False)` keeps apart.** The argument is called bPrefixName and works the other way round. So `bind` sends False
  (`NAME$0$LAYER`) and `insert` sends True. Up to 1.10.0 the two were swapped.
- **A multiline keeps the shape it was made with,** 1 wide on its centre line. Setting `MLineScale` shows only after `Update`, and
  `Justification` only after its points are set again. CMLSCALE and CMLJUST do not count for one made over COM. So Heron sets both, sets
  the points again and updates it.
- **WIPEOUTFRAME takes only a 16-bit number.** It is set with `set_variable`, which asks again that way.

## D-203 - A box is looked for among the windows when Windows does not name it

**Decided:** 2026-12-27, from live rows V6 and V7 (#454). **Status:** in force; adds to D-66. The cause was recorded in AutoCAD 2027. The fix
was seen working there: ten boxes in a row (row V9).

- **What was wrong:** the dialog watch asked Windows for AutoCAD's last active box (`GetLastActivePopup`) and nothing else. Twice in ten boxes
  Windows named AutoCAD's own main window instead, 0.16 seconds after the box opened, with the box still open. Heron saw no box, and the job
  waited until a person pressed OK.
- **Now:** when that names no box Heron may close, and AutoCAD's main window is blocked, the watch goes through AutoCAD's own windows, the
  front one first. Every rule of D-66 still holds for what it finds.
- **A box found this way must be a standard Windows box or have a title bar,** so that a tooltip or an open list is never closed.
- Why Windows names the main window is not known. The fix does not depend on it.

## D-202 - One AutoLISP form never goes to AutoCAD as a line over 2,000 characters

**Decided:** 2026-12-27, from live row AW9 (#452). **Status:** in force; replaces the limit of 1,750 in D-129. Measured in AutoCAD 2027 and its
console. The refusal was seen working there (row AW9).

- **What was wrong:** AutoCAD 2027 runs one form on a line of 2,046 characters, and from 2,047 it works at full speed for ever. Heron puts about
  500 characters round each piece, so its limit of 1,750 let such a line through. It froze two AutoCADs.
- **One form may be 1,450 characters,** so that with Heron's part the line stays under 2,000. `autocad_send_command` refuses a longer form too.
  Whole short forms and command words one after another are fine at any length, and go through.
- **A line break inside the form is not used.** It worked in the console. In AutoCAD it was tried once, in a window that had been frozen before,
  and AutoCAD showed its error box. It may come back when a fresh AutoCAD proves it.
- Older AutoCADs are not measured. The limit is the same for all of them.

## D-201 - Walls, the map location, jogged sections, saved views and split screens follow what AutoCAD 2027 really does

**Decided:** 2026-12-27, from the live rows AR4 to AR7, AQ6, AQ11 to AQ13, AH19, AH20 and AV6. **Status:** in force; replaces the coordinate
system and the two trial forms of D-111, the layout by legs of D-152, and in D-128 what a view without a LayoutId means. The walls, the location
and the sections were run in AutoCAD 2027's console with the plug-in's own code. In AutoCAD itself nothing of this is run yet.

1. **A wall's faces come from the plain offset of its path.** The offset that is given a plane answers `eNotImplementedYet` for polylines, arcs,
   circles and ellipses, so no wall could be made. An arc too tight for the wall is refused by its radius before the offset: AutoCAD leaves such
   an arc out without a word, and the wall is then not even along its path.
2. **A drawing is placed with local coordinates.** With grid coordinates AutoCAD takes the drawing's own numbers for the map's, and ignores the
   point, the north and the units. So every placement was refused. The reference point is the site in the system's metres.
3. **Without a coordinate system the place gets its own UTM zone,** such as UTM84-39N for Doha. AutoCAD ignores the scale settings. In
   WORLD-MERCATOR, the default before, 100 m drawn was 91 m on the ground at Doha and 50 m at 60 degrees north. All 120 zones were measured
   at 12 places each: at most 0.71 m off in 100 m. The check allows 2 %, no longer 10 %, and a system that fails it is named.
4. **A jogged section is cut leg by leg.** AutoCAD puts the cuts of the whole line on the first leg's plane, so an angled leg came out short, and
   the second cut was left out. Each drawn leg now has a plane of its own for a moment, held between its corners. The plane that stays in the
   drawing is still the whole line.
5. **A saved view belongs to the model when its own paper space mark says so.** AutoCAD keeps no layout for a model view, so COM says none, and
   `replace=true` was always refused. The plug-in reads the mark (`view_space`). An older plug-in cannot, and the refusal stays.
6. **Split screens.** The view on screen is read before the last split is deleted, because the tile on screen belongs to that split. AutoCAD's codes
   for "3 Left" and "3 Right" put the big one on the other side, so Heron gives the other code. Back to one is AutoCAD's own VPORTS Single: a
   configuration of one viewport left the split as it was.

## D-200 - Close-ups are cut from one plot when the plotter has a size big enough

**Decided:** 2026-12-27, for #344. **Status:** in force; changes how D-102 makes its close-ups, not what they show. Small previews were measured
in AutoCAD 2027. A full-width preview is tested offline only.

- **What was slow:** almost all the time of a preview is AutoCAD's own plotter, about 2.7 seconds a plot. `detail=2` plotted five times.
- **Now:** the whole is plotted as before, and the close-ups are cut from one bigger plot. In AutoCAD 2027 five plots took 14.4 seconds and two
  took 6.3, each measured once on a small drawing. Nothing is scaled, so a close-up has the plotter's own pixels and is at least as sharp.
- **They show the right place.** In all four cut close-ups the frame, two lines and a circle were within one pixel of where they are drawn. In a
  close-up AutoCAD plotted alone it was the same.
- **Only when the PNG plotter has a size big enough.** Its own sizes are enough for `width_px=640`. The usual width needs about 3300 x 2480,
  which a modeller can add in the Plotter Manager. Without it there are five plots, as before.
- **Heron does not make that size itself.** The code is there and switched off (`OWN_PLOTTER`), because it would write two short-lived files
  into the user's AutoCAD folder. That waits for the owner's yes and a live check.
- **When the big plot fails or cannot be read,** the close-ups are plotted one by one, and the big plot is not tried again in that session.

## D-199 - A viewport's scale is the one on paper, also on a sheet measured in inches

**Decided:** 2026-12-27, for the leftovers of #421. **Status:** in force; goes on from D-192. Tested offline only.

1. **AutoCAD's number is not always the scale.** `CustomScale` is paper units per drawing unit. For a drawing in millimetres on a sheet in
   inches, 1:50 is 0.02 / 25.4. Heron set 0.02, which came out 25.4 times too big. `scale_set` gives AutoCAD's number and `scale_note` explains it.
2. **What people read keeps the real scale:** its name, the annotation scale, the title block and what "fit" finds.
3. **Only that pair of units is turned.** A drawing in inches on a sheet in millimetres is most often a millimetre drawing begun from an inch
   template, so its viewports are right already. Metres keep their own way.
4. **A start nobody heard is told as `unheard`, not as an end.** An end could arrive before the start, and would leave the save guard on.
5. **A paper name matches a printer's own name only when it is the same plain size.** `psk:ISOA3` is A3. Super, Extra, Plus, Oversize and
   envelopes are other sizes. B4 is not guessed: ISO and JIS each have one.
6. **The lost end of an AutoLISP call stays as it is** until it is measured.

## D-198 - A camera view is sized as AutoCAD sizes its own, and half-hour time zones get AutoCAD's codes

**Decided:** 2026-12-27, from the live rows AE2, AE3 and AE8. **Status:** in force; replaces point 7 of D-192, and in D-86 the 36 mm frame
and the code for minutes. Measured in AutoCAD 2027 first; the fixed plug-in is not run there yet.

1. **A lens is measured over the picture's diagonal, 42 mm.** AutoCAD's own CAMERA, at 24 mm, saved a view of 9912.1 by 6608.07 for a target
   6807.5 away: 42 mm from corner to corner. Heron worked over the width (36 mm), so its 24 mm was 21.5 mm on a nearly square window
   and 25.9 mm on a wide one. A view put at the new size read 24.00 on screen.
2. **`field_of_view_degrees` is what the picture shows from left to right.** It depends on the shape of the window, as the view itself does.
3. **`LENSLENGTH` is no longer used to check a view.** Only the CAMERA command writes it. Restoring a view leaves it alone, a view of
   CAMERA's own too. The rows AE2 and AE3 failed for that. They measure the picture now.
4. **Camera views that are already saved stay as they are.** Heron never resizes a view nobody asked about; `replace=true` makes it again.
5. **The TIMEZONE code is hours x 1000 plus minutes x 10:** India 5300, Nepal 5450, as in
   [Autodesk's table](https://help.autodesk.com/cloudhelp/2027/ENU/AutoCAD-Core/files/GUID-E3E3BE84-74E4-40E5-9F44-AFBA6C3C7FEC.htm). Heron
   wrote 5030, which AutoCAD refused, and then changed nothing. Whole hours, such as Qatar's 3000, were right.

## D-197 - A change goes into the drawing Heron checked, or nowhere

**Decided:** 2026-12-27, from the live rows CC6 and CG5. **Status:** in force; seen working in AutoCAD 2027.

- **What was wrong:** Heron looked which drawing is in front, asked the plug-in to begin, and only then took the drawing in front to work in.
  When another drawing came to the front in between, by a click or by another call of the chat, one step of a job was drawn in that one.
- **Now a change, a save or a command is held to the drawing that was checked.** Taking the drawing (`get_doc`) compares the two. Another one is a
  refusal that names both, and a played job stops there. It holds from the start of the job to its end.
- **The same drawing under a new name goes on.** Its window has a number that stays through a Save As; when the window was pulled out or docked,
  the name decides. A drawing that tells neither passes, as before.
- **Not held:** reading and looking outside a job, and the four tools that change drawings themselves (open, create, switch, check a folder).

## D-196 - A preview puts back the view that is on the screen, and a refresh belongs to the change it follows

**Decided:** 2026-12-27, from the live rows BO1, BO2, BO15, BO16, BY6 and CA5. **Status:** in force; seen working in AutoCAD 2027, except the last two tools under 2.

1. **A window preview from a 3D view keeps the view from AutoCAD's own variables** (VIEWDIR, TARGET, VIEWCTR, VIEWSIZE), not from COM's
   ActiveViewport. That object still holds the view from before the last zoom or orbit. So the view came back with another zoom, a view turned
   by hand could come back flat, and nobody was told. It goes back in this order: direction and target, zoom, perspective last. The zoom is now read
   back too, and a zoom that does not come back is in `warning`. This changes how [D-160](#d-160---three-defects-from-the-fan-coil-cad-blocks-a-window-preview-in-3d-a-black-section-face-one-block-to-import) saves the view, not what it promises.
2. **A regen that follows a change is made inside its undo mark.** After the mark it is an undo step of its own: the first Ctrl+Z seemed to do nothing.
   Changed: text in blocks, draw order, switching lights, changing a light. A test looks for a regen after a mark in every tool.
3. **A label's leader gets no arrow scale while the dimension style is annotative.** AutoCAD refuses it, so the whole label failed and its text
   and line were left behind. The annotation scale sizes the arrowhead. `arrow_scale` is then left out of the answer, and `arrow_note` says why.

## D-195 - A live check leaves AutoCAD idle between a save and a close, and names the AutoCAD it works in

**Decided:** 2026-12-27 ([#443](https://github.com/Ajmalpshaik/Heron-AutoCAD/pull/443)). **Status:** in force. The scripts are tested offline only.

- **After a save the runner waits 1.5 seconds and makes one read before it closes that drawing.** The plug-in of 1.10.0 ends AutoCAD when a
  drawing is closed straight after a save ([D-191](#d-191---a-closed-drawing-is-never-read-and-what-the-second-live-round-showed)), and the rows must also run with it.
- **With two AutoCADs connected the runner needs `--autocad` and a process number.** It never picks one itself.
- **A row about two chats starts a second Python process.** It works only in the runner's own drawing, and that row ends it.

## D-194 - A release run started by hand tries the update from older releases

**Decided:** 2026-12-27 ([#441](https://github.com/Ajmalpshaik/Heron-AutoCAD/pull/441)). **Status:** in force; ran on GitHub's machine, which has no AutoCAD.

- **The trial installs v1.10.0, v1.9.2 and v1.8.0, each by zip and by setup, and updates them to the new build.** It checks the files, Claude's
  entries, what the modeller saved, the refusals, the way back and the uninstall. It publishes nothing. A tag does not start it: run it by hand before a release, for it does not stop one.
- **A zip run over a setup install also renews the setup's `Install.ps1` and `CheckForUpdate.bat`.** The trial found that the old ones stayed.
- **Left as it is:** an old setup, then a zip, then an uninstall leaves 22 files in `Contents\R23`. The old uninstaller cannot know them.

## D-193 - The modeller can save their own start for the switches, and Windows asks for an administrator's yes

**Decided:** 2026-12-27, by the owner: his switches should stand as he set them at every AutoCAD start, without a question each time
([#444](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/444)). **Status:** in force. It adds one exception to
[D-59](#d-59---the-padlocks-live-in-autocads-memory-no-file-can-turn-one-on) (every start with the padlocks off) and to
[D-123](#d-123---the-erase-question-can-be-switched-off-in-settings-it-is-on-at-every-autocad-start) (the erase question on at every start).
Tested offline only; not tested in AutoCAD.

1. **Nothing changes until the modeller presses "Make this my default" in Settings.** Whoever does not press it starts as before: the
   padlocks and Ask to Keep off, the erase question on. No update and no setup saves a default.
2. **The default is kept in `HKLM\SOFTWARE\Heron\AutoCAD\StartSwitches`, one value for each Windows user.** Only an administrator can write
   there, so Windows asks when it is saved. That box is the question; Heron adds none of its own. A file, or the user's own part of the
   registry, was not chosen: any program the modeller runs can write those, a chat included, and Admin on lets a chat type any command.
3. **It is read once, when AutoCAD starts, and silently.** A click in Settings changes only the AutoCAD that is open. The log names the default.
4. **What does not read exactly as Heron writes it counts as nothing saved**, and AutoCAD starts the safe way.
5. **An office policy ([D-60](#d-60---a-windows-policy-can-hold-a-padlock-off)) is stronger.** A padlock that it holds stays off, also with a default that
   turns it on.
6. **Saving the normal start takes the value away.** So the way back is: set the switches as they were, and press the button again.
7. **AutoCAD still starts disconnected** ([D-73](#d-73---autocad-always-starts-disconnected-no-file-can-make-it-connect)). No chat reaches it before the press on Heron.

What it costs: with Changes, Admin and Publish in the default, a connected chat may do everything from the first minute. And an AutoCAD that
was itself started as administrator can write the value without Windows asking, so a chat with Admin on could, too. Do not run AutoCAD as
administrator. An uninstall leaves the value; Heron's setup has no administrator rights to remove it.
## D-192 - What AutoCAD measured for the rows that failed: sizes and names in its own terms

**Decided:** 2026-12-27, from the rows of [#437](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/437) and a measuring run in AutoCAD 2027. **Status:** in force. The causes in
points 1, 3 and 4 were measured in AutoCAD, that of point 2 was read in the plug-in's log. The fixes have not been run there.

1. **Paper read over COM is turned into the sheet's own units first.** COM gives a sheet's size and margins in millimetres, also when the
   sheet is measured in inches. Heron took them as inches, so a viewport on an A1 of 33 inches was 811 inches wide. The standard margins
   (20 / 10 / 10 / 10 mm) are turned into inches too. Margins you give are in the sheet's own units.
2. **A data link's name has none of the characters AutoCAD refuses in a name.** `A1:D6` becomes `A1-D6`. AutoCAD refused the name,
   and every cell range has a colon. That the colon is the reason is very likely, not proven.
3. **A new annotative dimension gets its style's sizes back.** AutoCAD divides a dimension's sizes by the scale when it becomes
   annotative: at 1:50 the 2.5 mm text read 0.05, and it was drawn 2.5 units high instead of 125. Only where
   DIMSCALE (or the named style's own scale) is over 1 or 0: then the style holds sizes on paper. At 1 it holds sizes in the model, and
   dividing those is right. What AutoCAD does not take back, or was too busy for, is told and not raised: the dimension is
   drawn already. An object that was there before, made annotative with `autocad_annotation_scales`, keeps its look, as AutoCAD does it. Not
   chosen: making the dimension's block again (measured: it changes nothing). Setting the scale factor first may be simpler; it is
   being measured.
4. **A distant light gets its place, its target and its direction together.** A drawing file has no field for the direction. The target
   stayed 0,0,0, and undo did not bring the direction back. That undo now does is likely, not seen.
5. **A table without a title gets its top row unmerged.** AutoCAD leaves the merge when the title is switched off. Seen working in AutoCAD as
   a single step, not yet in the tool.
6. **The camera keeps starting from a blank view.** Asked for from 2D Wireframe, AutoCAD then goes to its 3D Wireframe by itself and shows
   the perspective. So no warning is needed there; the check was wrong. From a copy of the view on screen, 2D Wireframe would stay.
7. **The lens is left as it is for now.** AutoCAD measures a lens over the picture's diagonal (42 mm), Heron over its width (36 mm). On
   the wide screen of the run Heron's 24 mm was AutoCAD's 25.9 mm. Why `LENSLENGTH` stays 50 after a saved view is restored (row AE3) is not
   known yet: a view AutoCAD saved itself did the same.

## D-191 - A closed drawing is never read, and what the second live round showed

**Decided:** 2026-12-27, from the first run of the plug-in with D-189 in AutoCAD 2027. **Status:** in force. The faults were seen in
AutoCAD. Points 1 and 2 were seen fixed there the same day, points 3 and 4 not yet.

1. **After a save, only the drawing's address is kept, and it is compared with the drawings still open.** Before, the plug-in waited until
   AutoCAD was idle and then asked AutoCAD about the saved drawing. Closed by then, its memory was gone, and AutoCAD ended by itself
   ([#439](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/439)). .NET cannot catch that error, so a `try` does not help. In the plug-in since v1.8.0. The palette's undo watcher
   looks first whether its drawing is still open, too.
2. **Heron counts only the looks that can leave an undo step.** "Undo that" after setting the sun did take it back, but answered OUTCOME
   UNKNOWN: AutoCAD does not count such a change, so Heron suspected an empty step of its own. Since [D-189](#d-189---the-banner-belongs-to-autocads-window-as-in-revit-and-a-look-takes-only-a-read-lock)
   a look of the plug-in leaves none, and the plug-in now says so (`looksLeaveNoStep`). **But a selection made over COM still leaves one** when
   it finds something (listing objects one by one, for example), and a preview leaves two. All measured on 2026-12-27. So a look counts as
   clean only when it is on the measured list and made no such selection. With an older plug-in nothing changes. Not chosen: looking at
   the plug-in's version, for a build from `main` has the number of the last release.
3. **A scale refused because a sheet is in front says that**, not that the scale is missing in the drawing's list.
4. **The place of the Settings window is saved when the modeller lets go of it**, not only when it closes. A crash with the window open
   lost it. The log says so each time.

## D-190 - The first run of the old check rows: the UCS, clash volumes and copies between drawings

**Decided:** 2026-12-26, from groups D, E, F, AA, AB, AC, Y and part of AE in AutoCAD 2027. **Status:** in force. The faults were seen
in AutoCAD. Points 1 to 5 were seen fixed there the same night, point 7 not yet. What is not explained yet is in [#437](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/437).

1. **AutoCAD does not delete the current UCS**, so `autocad_set_ucs` failed the second time in a drawing. A spare UCS is now current
   for a moment while the old one is replaced. When that fails, the old one is put back under its name and is current again.
2. **The points that give a UCS its axes are 1,000,000 units out, not 1.** AutoCAD works the axes out from the points. At an origin of
   40,000 the last digits of a point 1 unit away are lost, and it refused the axes as "not perpendicular".
3. **`UCS World` goes over COM, not through the plug-in's typing.** A typed line can stay unread ([D-188](#d-188---what-the-first-live-run-of-the-newest-plug-in-showed-autocads-undo-list-typed-text-and-settings-are-not-what-was-assumed)):
   the answer read the old UCS, and the line would have turned the modeller's UCS much later.
4. **A clash is always measured on the overlap solid**, which is erased again unless it is asked for. AutoCAD gives no volume without it.
   When AutoCAD does not let one go (a locked layer), the answer names it in `left_in_drawing`.
5. **Objects in a list inside a list come from pywin32 unwrapped.** `CopyObjects` answers so; the copies are now wrapped before they
   are moved.
6. **A check types `-VPOINT`, not `VPOINT`.** The second opens a box in AutoCAD 2027. Heron never touches a box that was open before
   its own job, so the run stood still until somebody pressed Cancel.
7. **A saved view's centre has two numbers, measured from the view's target.** Heron sent three, AutoCAD refused them, and nobody was
   told: each view saved from corners had the middle of the screen as its middle. The target is now 0,0,0, and a refusal is in the
   answer.
8. **Heron does not add a missing annotation scale by itself**; it says that the scale is not in the drawing's list. Not chosen: typing
   `-SCALELISTEDIT`. Tried once, its prompt stayed open and AutoCAD answered nothing until somebody pressed Esc.

## D-189 - The banner belongs to AutoCAD's window as in Revit, and a look takes only a read lock

**Decided:** 2026-12-26, on the owner's word: the banner "is coming in the center, but it is not along with the window ... in Heron for
Revit the banner is correct, as per that you can update here". **Status:** in force. Not tested in AutoCAD.

1. **The banner belongs to AutoCAD's window.** The window is now its owner in Windows, so it is minimised and brought back
   with AutoCAD. It stands in the middle, **16 px from the top edge** as in Revit. Until now it stood 110 px down, below the
   ribbon. While it shows, it goes along when the window is moved or resized (looked at ten times a second). When a job
   begins while AutoCAD is minimised it stands at the top of the screen, as in Revit. Measured with a stand-in window: in
   the middle to the pixel after a move, a resize and a minimise, and still moving while that window's own thread was busy
   for 4 seconds. A card whose job ended while AutoCAD was minimised does not come back with it.
2. **A job of the plug-in that only reads takes a read lock.** Locking a drawing for writing leaves an empty undo step even when
   nothing is written ([D-188](#d-188---what-the-first-live-run-of-the-newest-plug-in-showed-autocads-undo-list-typed-text-and-settings-are-not-what-was-assumed)). Should AutoCAD ask for more, the job runs once more with the lock it had before, and
   the log says so. Jobs that write are not changed.
3. **No layer states is an empty list.** AutoCAD gives no list at all for a drawing that never had one, and that ended in an error.

## D-188 - What the first live run of the newest plug-in showed: AutoCAD's undo list, typed text and settings are not what was assumed

**Decided:** 2026-12-26, from the first live run of the plug-in in main (AutoCAD 2027, rows BQ to CJ). **Status:** in force for the
server. The plug-in's own lock (cause 1) is a change of its own.

The run failed 9 of 32 rows. Three were faults of the check itself. The rest had these causes, each measured in AutoCAD:

1. **A look leaves empty steps in AutoCAD's undo list.** Locking a document for writing, a selection set and a setting each
   write one, with nothing in it. So "undo Heron's last change" with one `UNDO 1` undid an empty step and said it was
   done. Now Heron goes back past its own looks, at most two steps a look and 12 in all, and stops at the first step
   where something comes back. It does so only when the plug-in would have told that the modeller did something since, and
   when the change shows for certain once it is undone: its new objects are gone, its erased ones are there again, or its changed
   ones are counted. When it cannot tell, it takes one step only and says **OUTCOME UNKNOWN**. Not chosen: more
   steps whenever nothing seems to come back, because one step too many is the modeller's own work.
2. **After one `SendCommand`, AutoCAD leaves what the plug-in types in that drawing unread** until somebody uses the mouse or
   the keyboard there. This is the cause D-157 did not know. Posted window messages and settings do not wake it. A
   batch that has not started after 3 seconds (15 before) is called off and sent again over COM, which AutoCAD runs at once.
   That drawing's batches go that way for 5 minutes. Each try builds long objects in a variable of its own,
   because the first try's pieces are read later, after the second.
3. **Settings are typed.** RENDERTARGET, RENDERLEVEL, RENDERTIME and RENDERLIGHTCALC take a 16-bit number only and refuse
   the 32-bit one that Python sends. A refused whole number is tried once more as a 16-bit one.
4. **The sun object answers 30 and 60 degrees** for every date, time and place until AutoCAD has worked them out. Heron works
   the angle out itself (the Astronomical Almanac's short formula) and uses its own when the two are more than 1.5 degrees apart.
   `angle_from` says so.
5. **An error after `(command ...)` does not reach `vl-catch-all-apply`.** The code stops and nil comes back, which read as done. The
   value now comes back in a pair, and a missing pair is an error.
6. **An erased dimension leaves its hidden `*D` block**, with lines on the dimension's layer, and that keeps the layer. The block
   follows its dimension to another layer, so Heron puts each dimension on layer 0 just before it erases it. Not chosen:
   deleting the `*D` blocks, because AutoCAD also deletes the block of a dimension that is still there.

## D-187 - The plug-in's windows tell the truth; a Keep question once promised is asked, and a cancelled close connects again

**Decided:** 2026-12-26. From a reading of the whole plug-in before it is first run. **Status:** in force. Tested offline
only; **nothing was run in AutoCAD** ([NEEDS-CHECKING](NEEDS-CHECKING.md) group CM). Extends D-50, D-51, D-68, D-73, D-125 and
D-150.

1. **A job that began with Ask to Keep on is asked about, also when the modeller turned it off while the job ran.** The
   server asks one question, Keep or erase. With Ask to Keep off by then, the plug-in answered "keep" by itself, and what
   the job had erased was kept unasked, with the erase question still on.
2. **A close of AutoCAD that the modeller cancels leaves Heron as it was:** connected if it was, stopped if it was.
   Heron disconnects at `QuitWillStart`. Whether that comes before "Save changes?" was not seen, and Autodesk's pages do not
   say it; if it comes after, this never happens and nothing changes (row CM1). It is not a connect at start (D-73): the
   modeller had pressed Heron in this AutoCAD.
3. **Bridge Status says "Stopped" while Stop Heron now is on.** It said a chat can reach this AutoCAD.
4. **The palette's Undo types nothing while a command is open.** UNDO would go into that command as its input.
5. **A saved command that a chat saves again gets a new form in the palette** when its words, inputs, defaults or examples
   changed. The old values are not carried over. When only its steps changed, what was typed stays: the server reads the
   steps at Run.
6. **A viewport on a locked layer is refused before its sheet is put on screen**, and the refusal names the layer.
7. **eTransmit gives a read-only drawing's copy back its write right**, or its paths could not be set and the copy stayed
   in the temp folder. The modeller's own file is not touched. In a folder pack such a drawing no longer has the read-only mark.
8. **The banner is placed once more in Windows' own pixels**, for an AutoCAD on a second screen with other scaling. The
   wrong place was read from the code, not seen (row CM9).

---

## D-186 - A step that only looked did not do its work; a played job reads only in its own drawing

**Decided:** 2026-12-26. From #421. **Status:** in force. Tested offline only; **nothing was run in AutoCAD**
([NEEDS-CHECKING](NEEDS-CHECKING.md) rows CG10 and CG11). Extends D-176 and D-180. No plug-in change.

1. **A step of a sequence or saved command whose answer says `confirmed: false` is told apart, and stops nothing.** It
   counted as run, while the xref, the layer or the objects were still there. Now it is in neither `ran` nor `failed`:
   its `ok` is null with a `why`, `only_looked` counts such steps, `hint` names them, and the palette's Run says "1 of 2
   steps" with that hint, in red. **The steps after it still run.** Stopping there, as the player of long jobs does, could break
   a saved command that works today, so that is the owner's to decide. Both judge by `answers.only_looked`.
2. **`autocad_overkill` with `confirm=true` and nothing to erase answers `confirmed: true`**, as `autocad_delete_entities`
   does. A clean drawing is no reason to stop a job, or to say that a step only looked.
3. **A read step of a played job is held to the job's drawing.** The gate holds only a change to the drawing Heron
   checked. When the modeller brought another drawing to the front, a list step answered from that one. Its handles went
   to a later step, and when the first drawing was in front again by then, that step changed the objects with the same
   handles there. The player now names the job's drawing for each step and the gate refuses a read elsewhere, with the
   words it has for a change. A chat's own reads still answer from the drawing in front.
4. **The player uses only public names of `core/gate.py`** (a test holds it). What it needs moved into the gate as it was.
5. **`autocad_saved_command` names its own parameters that the action does not read**, such as `steps` with run, under
   `action=run` in `not_used` (D-178). Not told: an empty value, and `dry_run` with an action that only looks.

---

## D-185 - Find text looks wherever words are drawn, and says where it did not

**Decided:** 2026-12-26. From #388. **Status:** in force. Tested offline only; **nothing was run in AutoCAD**
([NEEDS-CHECKING](NEEDS-CHECKING.md) group CL). Extends D-134, D-168, D-173 and D-179. No plug-in change.

`autocad_find_text` said it searched all text, but read only text, mtext and block attributes. "0 found" for a word in
a multileader was wrong, and nothing said so.

1. **Multileaders, the typed words of a dimension and table cells are searched too**, after the texts, so the earlier
   pages of a long answer stay as they were. `source` has three new values: `mleader`, `dimension`, `table`; a table
   gives one match for each cell, with `cell` as "row,column" from 0.
2. **No selection over COM for them when the plug-in is there.** A selection costs the modeller an undo step. The
   plug-in's `entity_texts` (1.9.0 and later) already gives a handle for any object a filter picks; the words are then
   read by handle. An older plug-in: a selection over COM, as for texts.
3. **Text drawn inside a block is never in the list of matches**, since it belongs to the block. As in
   `autocad_find_replace_text` (D-173), a quick look says whether blocks hold a match, and `in_blocks=true` gives them.
4. **What was not searched is in the answer**: `searched` names the places, `not_searched` what was left out and why
   (more than 20,000 reads, a balloon with a block in it, an object that would not be read).
5. **`contains` also looks at the words without their formatting codes**, as wildcard and regex already did.
6. **A class name an answer gives (`AecDbDuct`) works as `entity_type` in `autocad_list_entities`.** No DXF name for it is known,
   so everything is selected and the class kept. Only there: erasing by a rule still refuses it. A class nobody has
   gets `type_note`, never a plain 0.
7. **`autocad_measure` keeps its total.** That a circle, an ellipse and a spline add no length was kept on purpose
   (D-134), and people compare those numbers. The answer now counts them in `length_not_counted` and names
   `autocad_total_length`, which measures them.
8. **A layer or a block of exactly the name given is that one alone** in the list, the search, the measuring and the
   counts (D-183 point 1; `block_pattern` does it for blocks). Layer M.DUCT was also M-DUCT there. A list and a delete by
   a rule now mean the same objects.

---

## D-184 - A stopped chat ends its job, and undo never takes the modeller's work

**Decided:** 2026-12-26 (#396 to #400). **Status:** in force. Tested offline only; **nothing was run in AutoCAD**
([NEEDS-CHECKING](NEEDS-CHECKING.md) group CK). Extends D-18, D-54, D-62, D-164, D-165 and D-177.

**What was still open.** D-165 point 3 and D-177 point 4 read as if a job always gets its end. They covered a chat that
is **gone** and a disconnect. A chat that only **stopped the call** (Esc, Stop, a time-out) stays there, and the MCP
library then cancels every later wait too, in a `finally` as well: the end, the log line and the answer to an open
question were skipped. The plug-in went on guarding a job nobody was doing: your Ctrl+S and Plot were refused, your own
boxes were cancelled, other chats were kept out, for up to 20 minutes or until the chat did something else.

1. **Only the tool's own work can be stopped.** From `begin` to the log line everything runs inside a shield
   (`core/gate.py`). Work on AutoCAD's thread that has not begun to write is called off; a write that has begun is
   finished, counted and told in the log; what a tool puts back is always put back. Then the end is sent, once.
2. **A question that is open stays yours.** The chat stopped, you press Discard two minutes later: it is taken back,
   in the drawing with Heron's mark (D-179). Nobody answers: the plug-in answers after 9 minutes, never "keep". The
   chat's next call waits 10 seconds, then is told what is still open. A stopped job is not asked about again, except
   for what it erased (D-50): a stop must not get round that yes.
3. **The server still closes with its chat's program**, in about two seconds. What is going on in AutoCAD is then left.
   A plug-in that ends lost jobs itself keeps its guard until AutoCAD is done; an older one is sent the end at once.
4. **The plug-in looks at each job by itself** (`EndLostJobs`), so one that is stuck holds up no other. A job nothing
   was heard of for 20 minutes is ended, whoever its chat is, but only after 3 seconds with no command and no change.
   The server says every 4 minutes that a long job goes on. **Two tests changed on purpose:** they said a job whose chat
   is there is *never* ended, and one Windows did not name at once after 20 minutes. "Never" is what kept your save
   blocked with an older server.
5. **Undo remembers a doubt.** Plug-ins 1.8 to 1.10 forget "the drawing changed since" at the next job, so the second
   "undo that" took your own work. The server now asks as each job begins and keeps the answer; the new plug-in keeps
   it for each chat. Not sure is refused: use Ctrl+Z. `autocad_set_variable` and `autocad_audit` are steps in AutoCAD's
   undo list, so after one of them an older change is not undone either. Nor is a sequence of several steps with no UNDO
   mark before it (Ask to Keep off): one step back took its last step only, and the answer said all was undone. After an
   undo Heron now looks whether what it had made is gone; it always meant to, but had lost the handles.
6. **REFUSED needs proof.** Layers, styles and settings are never counted, so "0 objects" proved nothing. A job that
   failed after it began to write is OUTCOME UNKNOWN, unless its error says "Nothing was changed" or "Nothing was sent".
   AutoLISP that left a command open, which Heron cancelled, is OUTCOME UNKNOWN too, in the line and in the log.
7. **An address file is deleted only when Windows says the process is gone.** "Access denied" is not that: Windows by
   default keeps a program only from *writing* to one run as Administrator, and who may look is up to that process's own
   access list (Microsoft: [Mandatory Integrity Control](https://learn.microsoft.com/en-us/windows/win32/secauthz/mandatory-integrity-control),
   [Process Security and Access Rights](https://learn.microsoft.com/en-us/windows/win32/procthread/process-security-and-access-rights)).
   Heron's pipe then tells whether it is an AutoCAD; with none the file is left alone and not counted.
8. **A new drawing is made once**: a busy AutoCAD is asked again only about the drawing it made.

**Follow-up, 2026-12-26 (#397, #413 to #419).** Two second readings after the merge found what the title above still
promised too much, and two more before the follow-up itself was merged. Tested offline only (rows CK12 and CK14 to
CK25).

- **An end came while the job's own work went on (#413).** The server waited 5 minutes for one operation, then said
  Outcome unknown and sent the end: the count and the dialog watch went off while AutoCAD still published, and D-167's
  care for the good old PDF was lost. For an operation that changes the drawing the guard on your save went off too;
  during a PDF there is none, because Publish is on: your Ctrl+S waits until AutoCAD is free. The plug-in now keeps the end until its operation is back,
  whatever way it ends, and begins no other job until then ("AutoCAD is still busy with ..."). A PDF is waited for 30
  minutes instead of 5. That is safe: the plug-in has no time limit of its own on a running operation, and the server
  says every 4 minutes that the job goes on. An operation that never comes back is an AutoCAD that hangs.
- **20 minutes counted from the begin (#414, #415)** for the dialog watch, the banner and the palette. They count from
  the last sign of life now. Point 4's 3 quiet seconds begin only once a job is over the limit; a test passed because
  they did not, and was corrected.
- **Undo took what is not a drawn object (#397, #416).** The plug-in now also counts a layer, a style, a layout, a
  setting, and any command or AutoLISP of yours. What only looks or writes a file (zoom, pan, regen, save, plot; the kinds
  Autodesk's help names under [UNDO](https://help.autodesk.com/cloudhelp/2027/ENU/AutoCAD-Core/files/GUID-2729A466-B199-4840-B92B-4D8A38A8ADB8.htm))
  is told apart: with Heron's UNDO mark it does not matter, without one the newest step may be that, so it is refused.
  What you do while Heron only *reads* is yours too: no read tool types a command (a test follows the code of each). Only
  what a preview makes AutoCAD run (a regen, a plot, another tab) is taken for Heron's.
- **One drawing, one number.** The front drawing is remembered by its place in AutoCAD, not by the number it had when it
  came to the front: a drawing just opened gets its number in the same moment, and which event comes first is not known.
- **A command whose end AutoCAD never told** kept a lost job, and your save refused, for ever. When AutoCAD waits and its
  own CMDACTIVE says that no command runs, the plug-in forgets it. Not while AutoLISP is followed: a routine that waits for
  a point need not show there.
- **Tools that wrote and did not say so (#417):** save, publish, eTransmit, both pattern tools, both check list files, the
  attribute sheet, open and new drawing. A stopped save was logged as "before anything was written", and "undo that"
  after a save or a loaded linetype went through. A test now follows the code of every tool that may write. A file job
  that fails never says "press Ctrl+Z": nothing of it is in the drawing, and you would undo your own work. It is REFUSED
  when Heron looked and there is no new file, else OUTCOME UNKNOWN: a file may have been written.
- **A stop holds between two tries (#417).** A busy AutoCAD turned a save away, you stopped the call, and the next try
  saved all the same: the first try counted as begun. It counts now only once AutoCAD took it.
- **Undo looks once more before it types (#418):** another drawing in front, work since the job began, the drawing
  closed and opened since, and, last of all, AutoCAD in a command. A busy AutoCAD is asked again there, and when it was
  busy as the change ended there is nothing to compare with: then it is refused. Discard looks for an open command too. A job told as NOTHING CHANGED is no
  last change.
- **A call that already waited (#419)** behind one that was then stopped hears why after the same 10 seconds; so does a
  job played from a file.
- **Correction:** the "up to 20 minutes" above is for a chat that is gone or a new job. In v1.8.0 to v1.10.0 a lost job
  blocked your save **without limit, until AutoCAD was restarted**: the guard had no clock, and neither a disconnect nor a
  new job cleared it.
- **What stays open with a plug-in of 1.10.0 or older:** it tells the server of drawn objects only. The server then
  compares by itself the number of layers, linetypes, styles, layouts, views and UCSs, the current settings, the UCS and
  [UNDOMARKS](https://help.autodesk.com/cloudhelp/2022/ENU/AutoCAD-LT/files/GUID-6F47FEE0-823D-4C0A-AAA4-DA11215BCDD3.htm).
  A layer you only renamed, froze or recoloured, a page setup or a draw order shows in none of them, and "undo that" can
  still take it. Such a plug-in also still loses its guard at the server's end. Update the plug-in.

---

## D-183 - Deleting a layer touches only that layer, and an answer gives the true reason

**Decided:** 2026-12-26 (#379 to #387). **Status:** in force. Tested offline only; **nothing was run in AutoCAD**
([NEEDS-CHECKING](NEEDS-CHECKING.md) group CJ). Extends D-158, D-162 and D-166.

`autocad_delete_layer` for M.DUCT also erased what was on M-DUCT: `.` is a wildcard to AutoCAD's selection filter.

1. **A name is a name.** A tool that means one layer escapes it (`literal_pattern`). A tool that offers wildcards uses
   `layer_pattern` (`tools/_shared.py`): a layer of exactly that name wins, anything else is the pattern it always was.
2. **What would stop AutoCAD is looked for before anything is erased**: a locked layer, a use inside a block, an
   attribute of a block on another layer. It is refused then, and the preview has it in `cannot_delete`. When AutoCAD
   still refuses, the error says how many objects are gone, which would not go, and that the layer is still there.
3. **A layer is made whole or not at all.** Linetype and lineweight are checked first; a value refused later takes
   the new layer, or the old values, back. `current` is read from the drawing.
4. **`skipped` and `failed` are two things.** Skipped: that kind of object has no such property. Failed: AutoCAD
   refused, with its reason, and the locked layer named. The hint about locks comes only with a locked layer.
   `originals_deleted` of a mirror is true only when all are gone.
5. **Sheets.** Page setups go back last first, so a sheet named twice gets its first one. An old title block on a
   locked layer refuses `replace_existing`; one that would not go for another reason is in `not_replaced` with a warning.
6. **The sun's place goes back when its date is refused.** Settings are not in the plug-in's count, so an error alone
   stood under "nothing was changed". What will not go back is "Outcome unknown", by name.
7. **One undo instruction, the gate's.** No tool text says Ctrl+Z beside it. A warning on finished work points to
   `autocad_undo_last`.
8. **Two tests read every tool file**, for a layer, block or sheet name given to a filter unescaped, and
   for undo advice. What is allowed is listed there with its reason.
9. **Not done:** `layer_pattern` in convert, geometry_tools and text_tools (query and takeoff have it since D-185).
   *(Added 2026-12-26, later the same day: done there too, in D-182 point 7. The name check that the follow-up below
   calls owed is done in D-182 point 9.)*

**Follow-up, 2026-12-26 (#402).** Tested offline only (rows CJ10 to CJ15).

- **No half-made object.** A creation tool calls `ready_properties` (`acad/tables.py`) before its first `Add...`: a layer
  name or linetype AutoCAD cannot take is refused with nothing drawn. What AutoCAD refuses after that is said with the
  object's handle and what it lacks (`PropertiesRefused`); it is not erased, since the object itself is right. A test
  holds every creation tool to it. Owed in blocks, geometry_tools and text_tools, where only the second half works.
- **Not one value taken is an error, not DONE**: render exposure, and the sun and light switches when nothing else was
  asked. Exposure lists its changes in `before_after`.
- **A layer state has its own reason**, per layer and state. The current layer is blamed only when it is the one refused.
- **A sheet named twice gets one title block**, and `named_twice` says it.
- **A linetype loaded for a refused layer goes out again.** If it will not, "nothing was changed" is not said.
- **The look for uses inside blocks stops at 5,000 objects**, and one whose block cannot be told counts as not known.
  Unless a real use was found, the layer is then refused with nothing erased, and the answer gives two ways on.

---

## D-182 - A drawing tool changes the whole object, in its own space, or leaves it and says why

**Decided:** 2026-12-26 (#389 to #394, #402, #404, #408). **Status:** in force. Tested offline only; **nothing was
run in AutoCAD** ([NEEDS-CHECKING](NEEDS-CHECKING.md) group CI). Extends D-97, D-96 and D-178. No plug-in change.

1. **Flatten** (`autocad_tidy_entities`) looks at both ends of a line and sets both; it is read back before it counts
   as done. A 3D polyline, a solid, a dimension, a vertical line or work on a tilted plane is not moved but named in
   `not_flattened`, with AutoCAD's own FLATTEN as the way.
2. **What belongs together stays in one space.** `autocad_make_block` inserts where the originals are,
   `autocad_place_along` and `autocad_label_segment_lengths` where the run is, and `autocad_break_at_blocks` cuts only
   in the block's own space. Before, a sheet's work landed in model space at paper coordinates.
3. **All of one object, or none of it.** Make block refuses two spaces and a locked original before it writes, and puts
   the insert in before it erases; if AutoCAD refuses the insert, the new definition goes too. A line that cannot be cut
   is whole and in `skipped`, and the others are cut. A cut line keeps its height along its length.
4. **Find and replace matches what is seen** (`acad/text.py`, `replace_words`). The text is cut into characters and
   codes; the match is made on the characters and every code is written back. A match across a change of format takes
   the format where it began, and the answer says so (`across_format`). One that would break a stacked fraction or join
   its neighbours into a code is left and named (`not_replaced`). A `find` that names a code (`%%c`, `\P`) and matches
   no words is matched on the codes, as before.
5. **A batch in a set UCS makes what it makes in world**: a rectangle never bulges, and `elevation` is measured from the
   UCS origin. World results did not move. So the z of a vertex of a polyline, rectangle or hatch, which world never
   used, is no longer used in a UCS either; both name it in `not_used` and point to `elevation`.
6. **An old-style 2D polyline gives three numbers a corner**, x, y and one AutoCAD ignores
   ([Autodesk's help](https://help.autodesk.com/cloudhelp/2015/ENU/AutoCAD-ActiveX/files/GUID-11CAC0D6-DFCF-4653-8403-CF5AFD689773.htm)).
7. **A layer of exactly the name given wins** (`layer_pattern`, [D-183](#d-183---deleting-a-layer-touches-only-that-layer-and-an-answer-gives-the-true-reason)
   point 9) in the text, tidy and geometry tools too. Wildcards stay where they were offered.
8. **A count says what it did not count** (#408): `not_counted` in `autocad_count_text`. The number itself stays as it
   was, and `autocad_find_text` ([D-185](#d-185---find-text-looks-wherever-words-are-drawn-and-says-where-it-did-not))
   looks in the other places.
9. **The names are checked before the first object** (`ready_properties`, #402) in make block, blocks along a run and from
   a schedule, length and field labels and tag numbers, which D-183 had left owed. A batch with a bad layer name in one
   step is refused as a whole, as before, but no longer leaves the layers of the other steps behind.

**Follow-up, 2026-12-26 (#409).** Tested offline only (row CI13). `autocad_find_text` and the pattern of
`autocad_count_text` answered 0 for "Ø50" where the drawing shows it and holds `%%c50`.

- **A search also matches the words as seen** (`seen` in `acad/text.py`): `%%c`, `%%d`, `%%p` and `\U+` as their signs.
  What matched before still matches, `%%c50` too. Only a wildcard that starts with `~` does not look at the signs: one
  more reading would let in what it leaves out.
- **What the answers give did not change**: the text as stored, and the same values in a count. One text counted apart
  because its sign is spelled in two ways is named in `counted_apart`, with the total of both.

---

## D-181 - An installed Heron runs, checks for a newer one and installs as the source does; both versions rise together

**Decided:** 2026-12-26 (#373 to #378). **Status:** in force. Extends D-56, D-68, D-99 and D-175. Tested offline only,
the installers on made-up Windows profiles ([NEEDS-CHECKING](NEEDS-CHECKING.md) group CH).

1. **The palette's Run.** In a release the server is `autocad-mcp.exe`, no Python. The plug-in no longer gives it
   `-m autocad_mcp`, told by the file's name because the servers already out write nothing else. The server takes those
   two words off by itself, for the plug-ins already out. So each new half works with each old one.
2. **The files the server reads that are not Python are a list** (`core/shipped.py`). The release packs the list, then
   starts the new exe with `--check-files` and stops when one is missing.
3. **"Check for a newer Heron"** read GitHub's list as one object (Windows PowerShell 5.1) and always said there was
   none. It now takes the highest version number that is not a draft.
4. **The zip's installer looks first**: install, going back and removing stop while AutoCAD is open or Heron's server
   runs. Heron never closes a program itself. New files are copied beside the old ones, checked and then renamed into
   place, which Windows does whole or not at all; after a failure the old ones get their place back and it says so.
5. **Only the copies the installer itself made lose Windows' "from the internet" mark.** The setup's files have none.
6. **The setup's uninstaller also removes a newer zip's plug-in files**: the `R..` folders and the list in Heron's own
   bundle, by name. Anything else found there stays, and so does all in `%LOCALAPPDATA%\Heron\autocad` that is the modeller's.
7. **A new release raises both versions.** The server carries the list of releases, so a release always has a new
   server. 1.9.1 kept the server's number of 1.9.0; that is refused now (`core/releases.py`).
8. **A release is built only after all of `ci.yml` passed** on the same code.

---

## D-180 - Steps say what they did not use and did not finish; a played job stays in its drawing

**Decided:** 2026-12-26 (#370, and #313's comment). **Status:** in force. Closes what
[D-161](#d-161---a-parameter-the-tool-does-not-have-is-refused-never-dropped) point 3 and
[D-178](#d-178---what-is-not-used-inside-a-list-is-named-and-the-work-is-still-done) point 6 left open. Tested offline only; **nothing
was run in AutoCAD** ([NEEDS-CHECKING](NEEDS-CHECKING.md) group CG).

1. **Named, not refused.** A tool's own parameter beside a step's `args` (`{"tool": "autocad_draw_line", "args": {...},
   "layer": "M-DUCT"}`), and what a saved command holds but no step of it reads, are still not used, as today, and now
   told in `warning` and `not_used` (D-178). Not told: any other key, which is the step's own note; null; a value the
   step runs with anyway. A job file already refuses every key it does not know; there `name` is the step's own name.
2. **A dry run says what it cannot know.** The dry run of a sequence, a saved command and a job runs no step, so its
   answer says: only a run can check the names inside a step's lists, and whether the drawing holds what the steps
   need. `autocad_saved_command` really saved and really deleted with `dry_run=true`; now it says what it would do.
3. **A step that did not finish is a failed step.** A batch with `completed: false` or `missing: 3` counted as run, and
   the line said a clean DONE. It now counts in `failed`, and `stop_on_error` stops there: the next steps build on what
   it left out. **A step with parts that failed (three objects on a locked layer) still counts as run and the next one
   still runs**, since saved commands that tidy a drawing are used that way; `failed_in_part` counts such steps, `hint`
   names them, and the first line and the palette's Run say it. Only for a step that changes: a read's failures are its
   findings. The player and the sequence judge by the same code (`core/answers.py`), and the player now stops at
   `missing` too.
4. **Objects brought back always stop a job.** When the plug-in answered in its own words, the player did not see that
   the modeller had erased objects brought back, and went on. It now reads the gate's note too, which always says so.
   Tests fail when a sentence of the gate that the player goes by is reworded.
5. **A job stays in the drawing it began in.** The gate is free between two steps, so another call of the same chat
   (a second agent, or calls sent together) could check another drawing, and the rest of the job was drawn there. Before
   each step the player lets the waiting calls through, then looks which drawing Heron has checked; nothing is awaited
   between that look and the step's own turn at the gate. A Save As is the same drawing: known from the plug-in's
   document events, as the gate knows it (D-98), and from the answer of the job's own save.
6. **A job that ran under another drawing name asks.** After a Save As the job was not recognised, and a new chat could
   play it again on top of itself. Without `start_at`, and with no `drawing` in the job, it is refused with the choices:
   the same drawing (nothing to do, or where to go on), or another one (`start_at=1`). The price: one job played in many
   drawings needs `start_at=1` in each, or its `drawing`.
7. **The player does not give the one-chat hold back.** The comment on #313 asked it of a script that had a hold of its
   own, beside the chat's. The player has none: its steps are the chat's own calls, and the chat goes on afterwards
   (looks, saves, plays the next part). Given back at the end of a part, another chat could get in half-way. The hold
   frees itself after 3 quiet minutes or when the chat ends, and `autocad_use_autocad(release=true)` frees it at once
   ([D-165](#d-165---the-one-chat-hold-a-chat-that-is-gone-lets-go-at-once-a-chat-can-let-go-itself-the-refusal-says-how)).
8. **Undo is said as it is.** The server's instructions and the catalogue called a sequence one undo step. Each of its
   steps is one of its own, as in a saved command and a played job.

---

## D-179 - Undo and check in the drawing with the mark; two kinds of old polyline; tests kept away from a real AutoCAD

**Decided:** 2026-12-26. From #369 and #363. **Status:** in force. Tested offline only; **nothing was run in
AutoCAD** ([NEEDS-CHECKING](NEEDS-CHECKING.md) group CF). Extends D-63, D-136 and D-177. No plug-in change.

1. **Heron remembers which drawing its UNDO mark is in**, by its window (expected to stay the same through a
   Save As, not proven), then by its name. UNDO Back is sent only when that drawing is in front; otherwise nothing is sent and the answer says how to
   do it by hand. It would have gone back to a mark of another drawing, into the modeller's own work there. This
   holds for Undo the whole change, Discard and a dry run.
2. **The look after it is in that drawing too**, in front or not. A look that failed is said as that, and no longer
   as an undo that failed.
3. **Undone, or not undone, only with proof.** The plug-in counts erases in every open drawing and tells the server
   the handles only. A handle that was in this drawing *before* the undo was not erased here, so finding it after
   the undo proves nothing: "could not check". One that is not here after the undo is "not back" only if no other
   drawing was open; else it may have been erased in another one, and the answer says so.
4. **`polyline2d` and `polyline3d` are two types (#363).** AutoCAD's filter has one name for both, and for meshes.
   The server tells them apart by class after the selection, so every plug-in works. When a plug-in's count holds
   more than the kind asked for, the count is made over COM: slower, but its layers are then right.
5. **Only the tests have a limit on Python's `socketpair`** (`tests/conftest.py`): 10 s, then a new pair and a
   warning, three times. Full runs stood still in it for ever. **Why Windows lost the connection is not proven.**
6. **No offline test can reach a real AutoCAD** (`tests/no_autocad.py`). One had asked the owner's open AutoCAD: it only
   read, and was refused before the UNDO mark. Every road is closed where Windows is asked: COM by name, its list of
   running objects, the plug-in's pipe and address files, starting the program, also in a Python script a test starts.
   A test that tries fails at its end, even when the tool made an ordinary answer of the error. Only `live` lifts it.

---

## D-178 - What is not used inside a list is named, and the work is still done

**Decided:** 2026-12-26 (#366). **Status:** in force. Closes point 4 of [D-161](#d-161---a-parameter-the-tool-does-not-have-is-refused-never-dropped).
Tested offline only; **nothing was run in AutoCAD** ([NEEDS-CHECKING](NEEDS-CHECKING.md) group CE).

`{"type": "line", ..., "linetype": "HIDDEN"}` in a batch drew a continuous line and said DONE. The same for a name
nobody reads in a hatch hole, a custom pattern's family, a table cell, a spline edit, a text or dimension style, a
check of a check list, a layer of the standards rules.

1. **Named, not refused.** Batches people run today must keep running, so the work is the same as before. The answer
   gets `warning`, one plain sentence, and `not_used`: `{where: {name: {count, items, did_you_mean}}}`. Never a value.
   What is refused today is refused in the same words.
2. **The code that reads an item is the list of names it takes** (`core/unused.py`). The tool reads the same objects
   through a dict that remembers what it was asked for; what nobody asked for was not used. There is no second list to
   keep in step, and a radius on a line, or a diameter beside a radius, comes out right by itself. The price: an item
   is copied with `.copy()`, and all its names are read before giving up on it.
3. **Short.** Each name once, with its count and the first 10 items; at most 8 names; a long name is cut. The shape is
   objects and short lists, which a quiet answer keeps. Items are numbered as that tool's refusals number them, and the
   sentence says from which number; a hole goes by its operation's number. A name given as null asks for nothing and is not told.
4. **Three that are not a name nobody reads, but were dropped all the same**: `z` in `autocad_place_from_csv` when it
   is not 0, a sheet in `per_layout_attributes` that is not one of those filled, and a `centreline_layer` for a shape
   that draws no centre line.
5. **A test holds every tool parameter that takes objects**, found from the schemas. A new one fails until it refuses,
   or reads through `core/unused.py`, or its names are the drawing's own (attribute tags) and the missing ones listed.
6. **Not done:** the steps of a sequence and the inputs of a saved command, which are checked by the sequence.

---

## D-177 - Bring them back in the right drawing; a disconnect ends its job; one log for several AutoCADs

**Decided:** 2026-12-26. From #358. **Status:** in force. Tested offline only; **nothing was run in AutoCAD**
([NEEDS-CHECKING](NEEDS-CHECKING.md) group CD). Extends D-50, D-162 and D-165.

1. **Each erased object comes back in the drawing it was erased from.** The handles were looked up in the drawing in
   front, and every drawing uses the same handles: an object erased there long ago could come back instead. Drawing
   and handle now stay together to the end, for all of them, not only the 200 the chat is told.
2. **An open drawing has its own number, never given twice.** Not its name (two unsaved drawings, one file name in
   two folders), and not its address in memory alone (AutoCAD may give a closed drawing's to the next one).
3. **Never a guess.** A drawing closed meanwhile, or one AutoCAD did not name, gets nothing back, and the answer says
   how many came back, how many did not, where and why. It goes in `message`, which every server already passes on.
4. **A disconnect ends the job left running**, or with Publish off the modeller's own Ctrl+S stayed blocked: the end
   had no pipe to come by. Only after AutoCAD has been in no command for 3 seconds, so a save inside what the chat
   had already sent is still stopped. The same clean-up now ends a job whose chat Windows did not name, after 20
   minutes, and a begin whose chat had stopped waiting for the answer.
5. **The add-in log is written by one AutoCAD at a time.** A line that met another AutoCAD's was dropped without a
   word. It now waits up to 0.1 s, then is kept and written with the next line. Each line has the process number:
   `09:15:01.123 [12345:1] message`; older lines have the thread alone, `[1]`. The file name is the same.
6. **A test that did not run is never shown as passed.** The tests of the real Python client against the plug-in's
   server passed without running on CI. That job now has Python; elsewhere without it they show as skipped.

---

## D-176 - A long prepared job is played by one tool, each step a real call; quiet says help once

**Decided:** 2026-12-26. From #313 and #332. **Status:** in force. Tested offline only; **nothing was run in
AutoCAD** ([NEEDS-CHECKING](NEEDS-CHECKING.md) group CC).

1. **A tool, not a script.** The release is one program with no Python and no `tools/` folder, so a script would
   exist only for someone with the source. `autocad_play_steps` works for every user, in every chat.
2. **It does not hold the gate; its steps do.** The gate takes one call at a time, so a player inside it would wait
   for itself. It sends each step by the door a chat's call comes in by (`mcp.call_tool`): the step has its own
   padlock, units check, hold, Keep or Discard, and line in the log. AutoLISP needs Admin as ever. It is the only
   such tool (`calls_other_tools`), it may never touch AutoCAD itself, and tests hold it to both.
3. **Everything is checked first, offline**, with the checks a sequence makes, and AutoLISP's brackets too.
4. **The file is data.** Caps: 10 MB, 5,000 steps. Nothing in it is evaluated and an unknown field is refused. A
   step may take only handles and numbers from an earlier answer, so a text in a drawing can never become AutoLISP.
   `autocad_status` cannot be a step: the chat must look at the units itself.
5. **Parts.** Chats give a call about a minute, so a part ends after 45 seconds between two steps. Each step is
   written down before it is sent and after it answered (`%LOCALAPPDATA%\Heron\autocad\played`: numbers, names,
   handles, never an answer). A step that never answered is "not known" and is never sent again by itself; a job
   that ran in a drawing runs again there only with `start_at`.
6. **It stops when in doubt.** Error, refusal, unknown outcome, an answer other than `expect`, an answer that says its
   own work failed, work the modeller did not keep, and any AutoCAD box the step did not ask for. "Did not run" is
   said only on proof; anything else is "not known: look at the drawing first". A job is not one unit: a step that
   ran stays.
7. **No single undo.** One mark over hundreds of calls, some of them commands and saves, could not be kept honestly.
   The answer says so, and to save first.
8. **`autocad_sequence` keeps its 60 steps and its Changes-only rule.** One thing is put right: a step now runs with
   the values it was checked with (`"false"` was checked as no and ran as yes).
9. **Quiet (#332).** Only `next`, `note` and `tip` are help. In a quiet sequence one that repeats is given once, a
   step's own name inside it not counting as a difference. Every other field stays in every step, and so does a
   `note` that says how the step ended or that stands beside a failure. Lists of warnings stay whole; what failed,
   was refused, skipped or missing is named, no longer only counted.

---

## D-175 - Status says what fits, an opened drawing is ready, and a failure is logged as one

**Decided:** 2026-12-26. From #306, #309, #316, #328 and #359. **Status:** in force. Tested offline only;
**nothing was run in AutoCAD** ([NEEDS-CHECKING](NEEDS-CHECKING.md) group CB).

1. **Which versions belong together is written once**, in `core/releases.py`: one line per release. `autocad_status`
   says it in `versions`: MATCH, DIFFERENT RELEASES (and which part to update), or NOT KNOWN. The two parts are
   numbered separately, so different numbers alone mean nothing; a pair not in the list is "not known", never a
   mismatch. `make_release.py` and `check_structure.py` stop when a version is raised without its line.
2. **AutoCAD held by another chat is connected.** `autocad_status` then answers `connected: true` with
   `in_use_by_another_chat: true` and how to free it. It reads nothing from the drawing, so the drawing stays unchecked.
3. **A drawing `autocad_open_drawing` opened counts as checked**, when its units were read, it can be written to, and
   the plug-in's events show this call opened it. `checked` says so. The guard (#48, D-98) is unchanged for a drawing
   the modeller opens, the same one opened again by hand, a read-only one, and one that was already open.
   `autocad_create_drawing` counted already. `autocad_switch_drawing` does **not**: it brings forward a drawing the
   modeller opened, and reads no units.
4. **The log agrees with the first line of the answer (#359).** A LISP error, a job of which nothing worked, and a
   time-out come back as ordinary answers; they were logged as done. Now they are logged as failed or unknown, so
   `autocad_gaps` counts them. A job that worked in part is still done. A command still waiting is OUTCOME UNKNOWN.
5. **A change undone whole counts nothing.** The answer no longer shows the old erased count beside "undid the whole change".
6. **Gone, or running and silent (#328).** When COM does not answer, Windows says whether that AutoCAD still runs and
   the plug-in, over its own pipe, in which command it is; the message says only that. **Why COM went silent once with
   AutoCAD running is not known**, so no cause is named and nothing is tried more often than before.
7. **A layer's extents are model space's (`autocad_get_extents`)**, as the whole drawing's were. A layer that is only
   on sheets is measured there, and `note` says so.

---

## D-174 - Erasing by a rule: counted first, and only at the count that was agreed

**Decided:** 2026-12-26. From #305. **Status:** in force. Tested offline only; **nothing was run in AutoCAD**
([NEEDS-CHECKING](NEEDS-CHECKING.md) group CA).

1. **`autocad_delete_entities` takes a rule beside handles**: `layer`, `entity_type`, `text`, `block_name`, all of
   which must fit. Never handles and a rule together, never neither. Calls with handles answer exactly as before.
2. **Two calls.** The first erases nothing and counts by type, layer, wording and block. The second needs
   `confirm=true` and `expected_count`; it looks again and refuses, erasing nothing, if the count is another one.
   One function (`tools/_erase_rule.py` `matching`) finds the objects for both, so both mean the same ones.
3. **No "everything" rule.** Every alternative of a pattern needs a letter or a digit and may not begin with `~`,
   unless another input narrows it. An empty value is refused, never ignored.
4. **When in doubt, less.** Objects on locked layers, xrefs, viewports and other spaces stay and are counted apart
   (`left_out`), and so does an object that cannot be read. A name or a text that exists exactly means only that one,
   whatever wildcard characters are in it. `text` is the whole wording, not a part of it: `DN*`, not `DN`.
5. **The space is the one on screen** unless `space` says another; the preview names it, and the second call gives
   it back, so changing the tab between the two cannot move the erase.
6. **It goes over COM only**, slower than the plug-in's reads, so there is one meaning of the rule and not two.

---

## D-173 - Inside a block: its parts listed, its text found and changed; a material on a layer

**Decided:** 2026-12-26. From #322, #323, #324, #341 and #314. **Status:** in force. Tested offline only;
**nothing was run in AutoCAD** ([NEEDS-CHECKING](NEEDS-CHECKING.md) group CA).

1. **Find and replace says what it did not search (#341).** Text drawn inside a block belongs to the definition,
   which no selection sees. The answer always has `in_blocks`: not searched, and how many definitions hold a match
   when that is quick to know (up to 150 definitions and 600 parts). `in_blocks=true` searches and changes them,
   naming each block and its copies. Off by default: one change there shows in every copy.
2. **Changed copies of a dynamic block are searched too.** AutoCAD keeps each as its own `*U` definition with a copy
   of the parts; left out, those copies would keep the old words. They count under the block's real name.
3. **Never inside:** xrefs and what came from them (`SITE|LAMP`), sheets, the `*D` and `*T` lines of dimensions and
   tables (AutoCAD draws them again from the object), attribute definitions.
4. **One text AutoCAD refuses does not lose the others.** It used to raise part-way with some already changed. Now it
   is in `failed` with the reason; only when all are refused is it an error.
5. **`autocad_list_blocks(contents=...)` says what a block is made of (#324)**: its parts by type, layer, colour and
   material, `ByLayer` and `ByBlock` named, and its nested blocks. An option of the list, not a new tool.
6. **A material goes on a layer with `autocad_create_layer(material=...)` (#323)**, which already changes a layer that
   exists. The name is checked first; `autocad_list_layers` shows it, and takes a `name` filter (#314).
7. **A refused material names the way out (#322)**: what the objects are, and `solids_only=false`.

---

## D-172 - More reason words in the gaps report, added without moving old ones (2026-12-26, #307)

- Most refusals were logged as `other`. Eight new words: `no_converter`, `bad_lisp`, `not_found`,
  `file_unreadable`, `view_not_plan`, `not_written`, `command_refused`, `heron_error`; wrong values,
  old plug-in and AutoCAD refusals reuse the words that exist.
- New signs go after every older group, so no message changes the word it already had. A sign is a
  fixed phrase Heron writes, never a short word a file name or COM text could hold.
- Lines already in the log keep the word stored with them: only the word was kept, not the message.

---

## D-171 - A label's leader is long enough for its arrow, and a table takes column alignment and margins

**Decided:** 2026-12-26. From #336 and #317. **Status:** in force. Tested offline only; **nothing was run in
AutoCAD** ([NEEDS-CHECKING](NEEDS-CHECKING.md) group BY). Server only: no plug-in change.

1. **AutoCAD draws no arrowhead on a short first segment (#336).** Heron takes "short" as under **2 x the arrow
   size** (`MIN_LEG_ARROWS`), the arrow being DIMASZ x the scale put on the leader. The figure 2 is from
   Autodesk's forums; it was **not** found in Autodesk's documentation and not measured here.
2. **A leader that is long enough is drawn exactly as before.** Only a short one is reshaped, in this order: level
   with the line under the text (within 0.1 x text height), one straight line at the arrow's height; beside the
   text, a slanted first segment to a knee on that line, stopping short of the letters; one straight line to the
   far end, when it stays in the gap between line 1 and line 2 where it passes the text. The arrow point and the
   text never move. When none fits, the label is drawn as asked and `no_arrow` says so. With an annotative
   dimension style the real arrow size is not known to Heron: `arrow_note` says the scale was not used.
3. **Table alignment is for the data rows (#317);** the title and headings keep the table style's own. Margins are
   the whole table's. All are set while the rebuild is held, which is released even on a failure, and read back.
   That the AutoLISP way was slow because of the rebuild after each cell is **likely, not measured**.

---

## D-170 - The Settings window remembers its place and nothing else, and each row says what its switch really does

**Decided:** 2026-12-26, from the owner's request to polish Settings, fix its faults and "work on its memory"
(#353). **Status:** in force; adds to D-44 and D-45. D-59, D-73 and D-123 stand. Tested offline only;
**nothing was run in AutoCAD** ([NEEDS-CHECKING](NEEDS-CHECKING.md) group BX).

1. **Only the place is remembered.** `%LOCALAPPDATA%\Heron\autocad\settings-window-place.json` holds two
   numbers, the window's top-left corner in Windows' pixels, written when a window the modeller dragged is closed.
   Changes, Publish, Admin, Ask to Keep and the erase question stay in AutoCAD's memory: a chat can write any file the
   modeller can, so a file that remembers a switch is a file that turns one on. It is a file of its own, because
   one number in the plug-in's settings file makes the plug-in drop that whole file. Missing, damaged or edited,
   it means the middle of AutoCAD.
2. **Always whole on one screen** (`Bridge/WindowPlace.cs`). The window is modal and has no Windows title bar, so
   one opened off the screen looks like a frozen AutoCAD. A screen that is gone means the middle of AutoCAD. On a
   low screen the rows scroll and the footer's buttons stay. Bridge Status and the switch question follow the
   same rule; they are not remembered. Not taken: AutoCAD's own `persistSizeAndPosition`, which cannot be
   tested offline or told what to do about a missing screen.
3. **ON with no effect is amber.** Admin or Publish on while Changes is off says "On, but it does nothing until
   Changes is on." on its own row (`Bridge/SettingsRows.cs`, checked against `Permissions`). Red stays for a
   padlock that is really open. The lines say "Lets Heron ...", true beside OFF as well as ON.
4. **It says the padlocks go back to OFF when AutoCAD closes**, so nobody thinks Heron forgot them.
5. **A row is changed in place, never rebuilt**, so the keyboard and a screen reader stay on the switch pressed. The
   window looks at the settings again every second for a policy or the end of "keep the rest of this job".
6. **The keyboard:** Close has it first, so a stray Enter changes nothing; Alt and a letter presses a switch, which
   asks exactly as a click does. **Turn on has no letter**, on purpose: WPF takes a bare letter for an Alt
   one, so typing could have answered yes. Every lit, outlined and flat Heron button, the palette's too, shows an
   orange ring to someone using the keys.

---

## D-169 - The sun's angle is read after the change, a light says where it aims and can be changed, and render quality is one tool

**Decided:** 2026-12-26 (#321, #325, #326, #331). **Status:** in force; adds to D-86 and D-87. Tested offline
only; **nothing was run in AutoCAD** ([NEEDS-CHECKING](NEEDS-CHECKING.md) group BW). Heron still never renders.

1. **The sun's angle comes from a second read (#321).** `autocad_set_sun` gave the azimuth and altitude from
   before the change, 4 times out of 4, while `autocad_list_lights` right after gave the new ones. The likely
   cause is that the plug-in read them in the transaction that sets the time; that is **not proven**. So the server
   no longer uses that angle at all: it reads the lights again once the change is in, with any plug-in that has
   `set_sun`. An angle that cannot be read again, or that is still exactly the old one though the sun moved, is left
   out with `angle_note`. The plug-in's own answer keeps its fields, so an older server still shows the old angle:
   it is the server that needs the update.
2. **The light list gives the aim and the shadows (#326).** New fields only: `target` for a spot or web light
   (`targeted: false` when it has no target grip), `direction` for a distant light, `shadows`, `filter_rgb` and
   `lamp_preset`. A distant light gets no position: AutoCAD uses only its direction. What AutoCAD does not hold is
   left out, and an older plug-in is named in `note`.
3. **`autocad_change_light` is a tool of its own (#325),** not options on `autocad_switch_lights`: switching is on
   or off for many lights and lists what it switched, while a change has values before and after, as
   `autocad_change_viewport` does (D-166). Changes padlock, one plug-in operation, one transaction, all of the
   lights or none. Lights are named as in `autocad_switch_lights`. Only what is passed changes, so `kelvin` leaves
   a filter colour on (the answer says so) and `rgb` leaves the lamp. A spot that is moved goes on aiming at the
   same point. Refused: an aim for a point light, a place alone for a distant one, a place or aim for a light inside
   a block (it would be the block's own, turned with each insert). It is read again afterwards, and a value that
   reads back different is "Outcome unknown". An older plug-in is told to update; COM has no light object.
4. **`autocad_set_render_quality` writes four variables together (#331).** Autodesk's help says the same for 2016
   and for each release from 2020 to 2027 (pages RENDERTARGET, RENDERLEVEL, RENDERTIME and RENDERLIGHTCALC, read
   on 2026-12-26): RENDERTARGET 0 is by levels, 1 by time, 2 until stopped; levels 0-50; minutes 1-32767; light
   accuracy 0 simplified, 1 basic, 2 advanced. Levels or minutes always bring their own RENDERTARGET, which is what
   went wrong by hand. `draft`, `good` and `best` are **Heron's own** bundles: 1, 5 and 10 levels, as Autodesk
   describes its Low, Medium and High presets, with simplified, basic and advanced light. The light words are not
   the palette's (Low, Draft, High), because its Draft is the middle one and would be taken for `quality='draft'`.
   If AutoCAD refuses one, or it does not take, all go back. **Changes padlock, not Admin**: a fixed list of
   variables is not the escape hatch `autocad_set_variable` is (`tools/settings.py`). Not proven: that Render obeys
   the variables when a standard preset is current (BW8).

## D-168 - Finding and listing: a block by its real name, leaders with their text, answers that fit, extents of now

**Decided:** 2026-12-26. From #301, #303, #304, #308, #311 and #312, seen in live sessions on 2026-12-21 to
2026-12-24. **Status:** in force. Tested offline only; **nothing was run in AutoCAD**
([NEEDS-CHECKING](NEEDS-CHECKING.md) group BV). No plug-in change: it uses reads plug-in 1.9.0 already has.

1. **A block is found by its real name (#301).** DXF 2 holds `*U12` for a changed copy of a dynamic block, so a
   filter on the block's name missed it. `filter_pairs` now makes a first sieve (the name, plus every `*U` copy)
   and `select_filtered(block_name=...)` keeps those whose EffectiveName matches, wildcards included
   (`block_name_matches`, `wildcard_match`): one place, for every tool. `autocad_list_entities` asks the
   plug-in's `block_attributes` first (`plugin_placed_blocks`), so a big drawing costs one read; COM otherwise.
   `block_name` in answers is the real name; `stored_name` gives the `*U` one.
2. **A type name reported is a type name taken (#312).** `3dsolid` and `multiline` were missing; class names
   given for objects without a short name (`AcDbFace`) work too. `solid` stays the flat 2D SOLID. `dimension` now
   takes in the arc-length and jogged radius ones, whose DXF names differ.
3. **Leaders say what they point at (#303).** Points, arrow end first, and `attached_text` from COM's Annotation.
   Null means nothing is attached now: the answer says this does **not** prove its text was erased, and Heron never
   guesses from a text nearby. A link that cannot be read is said apart.
4. **An answer always fits the chat (#304, #311).** A chat refuses about 25,000 tokens, so an answer stays under
   40,000 characters (`acad/answer_size.py`): a page ends early with `next_offset` and `size_note`; one object too
   long on its own is cut and says so in `cut`. `compact=true` gives one line each. `autocad_find_text` gets
   `layer`, `match` (contains, wildcard, regex), `offset` and `total_matching`. Its option is `match`, not
   `pattern`, because `pattern` in `autocad_count_text` is a regular expression and one word must not mean two things.
5. **The whole drawing's extents are measured (#308).** EXTMIN/EXTMAX shrink only on ZOOM Extents, not on a regen
   (D-151). The plug-in's `entity_extents` over model space gives the box; a `note` says when AutoCAD's own
   differs. An older plug-in: the stored box as before, with a note saying it may be too big. A frozen layer's
   objects now count.

---

## D-167 - A PDF published again is made beside the old one, checked, then swapped in

**Decided:** 2026-12-26, for #334. **Status:** in force; refines D-41, D-66 and D-91. Tested offline on real files
only; **nothing was run in AutoCAD** ([NEEDS-CHECKING](NEEDS-CHECKING.md) group BU).

`overwrite=true` only let the path check pass. AutoCAD then asked "replace it?", the dialog watch said No (D-66), and
the plug-in and the server both took the old file still at the path for the new one: `published: true`.

1. **AutoCAD never writes over an old PDF (`Bridge/PdfSwap.cs`).** It publishes to a new folder `~heron-xxxxxxxx`
   beside the old PDF, under the **same file name** (a PDF's own title may come from it; not known), on the same disk.
   The new file must be there and begin with %PDF; then Windows swaps the two in one step (two renames where a share
   has no such step). The dialog watch still never says Yes. With nothing at the path AutoCAD writes straight to it,
   as before.
2. **The old PDF is never lost.** Any failure leaves it, and the answer is an error. Open in a viewer: the new one is
   kept as `<name> (new).pdf`, since a long publish is not thrown away. If AutoCAD opened a box and Heron closed it, the
   new PDF may lack sheets, so it does not replace the old one either: both are kept. Heron does not count pages.
3. **Read-only, or a path with no room for the temporary folder (22 characters more):** refused before plotting.
4. **The server looks for itself.** Same time and size as before, no file, empty, or not a PDF: an error starting
   "NOT published", so an older plug-in's `published: true` is not passed on. The server does not do the swap for an
   older plug-in: one place does it. A first publish with a closed box answers with `warning`, and the first line says so.

## D-166 - Sheets: a page setup lands whole or not at all, a copied sheet is a true copy, and a viewport can be changed

**Decided:** 2026-12-26 (#335, #339, #340, #342). **Status:** in force. Tested offline only; **nothing was
run in AutoCAD** ([NEEDS-CHECKING](NEEDS-CHECKING.md) group BT).

1. **`autocad_page_setup(plot_area='window')` works, and a refused page setup is put back (#335).** The
   corners went to `SetWindowToPlot` as three numbers; it takes two, so every window was refused after the
   plotter and paper were already written, under the words "nothing was changed". The corners now go as two
   numbers, lower left first, and a request that cannot work (no corners, no view name, a bad scale) is
   refused before anything is written. Each sheet's own page setup is kept in a temporary named one
   (`HERON_PAGE_RESTORE_n`, the way `autocad_export` does) and put back on **every** sheet of the call when
   AutoCAD refuses a step. A sheet that cannot be put back is named under "Outcome unknown". Another plotter
   named without a paper size keeps the sheet's size when that plotter offers it.
2. **A copied sheet keeps its source's page setup, except what the call names (#339).** The plug-in set every
   sheet, copy or new, to plot the layout at 1:1, and the server's default plotter was written on copies too.
   Now neither: the default plotter is for new sheets only (a plotter the caller names is told apart from the
   default, `_DefaultPlotter`), and the answer's `page_setup` is read off the sheet, with `kept_from`. A new
   sheet is made as before. After a plug-in that still resets copies (1.10.0 or older) the server writes the
   source's page back over COM, or says in `kept_note` that it could not.
3. **A copy's tab goes last (#340),** or `after` a sheet or at a `position`. AutoCAD's CopyLayout puts it at
   the second tab. Every tab gets its number, because AutoCAD wants them one after the other with none twice.
   This is a change to where copies land, asked for by the issue; the sheets of `autocad_sheet_set` with a
   template come out in list order too.
4. **`autocad_change_viewport` changes a viewport already on a sheet (#342),** on the Changes padlock, by the
   plug-in (`Viewports.cs`). The view is set whole from numbers (place, size, twist, view centre from the
   viewport's own target, then CustomScale), so a new size alone keeps the scale and the middle. It is read
   again in a **second** job after the commit, and a view that reads back different is "Outcome unknown", never
   DONE: the owner's first script had been reported as done while the view stood still. Refused: the sheet's own
   main viewport, a new size or place for a clipped viewport (its outline decides), a centre or twist for a 3D
   view, a scale in perspective. There is **no COM way round** for an older plug-in: COM has no view centre to
   write or to read back, so the call says to update Heron.

## D-165 - The one-chat hold: a chat that is gone lets go at once, a chat can let go itself, the refusal says how

**Decided:** 2026-12-26 (#316, #343). **Status:** in force.
Tested offline only; **nothing was run in AutoCAD** ([NEEDS-CHECKING](NEEDS-CHECKING.md) group BS).

1. **The plug-in knows the chat's process.** It asks Windows who is at the other end of the pipe
   (`Bridge/ChatProcess.cs`), so no server has to send it, none can claim to be another, and it works with every
   older server. A process is its number **and** the moment it was created: Windows gives numbers out again.
   When every process that spoke for the holder is gone, the hold is free for the next chat at once. When
   Windows will not say, nothing is assumed: the 3 quiet minutes decide, as before.
2. **Never under work.** While Heron itself works in AutoCAD for the holder, nothing frees the hold, a dead chat
   included. A job that runs over COM says nothing to the plug-in between its begin and its end, so after
   3 minutes another chat could get in half-way; now such a job keeps the hold for as long as its chat is
   there, 20 minutes at most. So does an open Keep, Discard or erase question: **Free this AutoCAD** waits for your
   answer too, as it already waited for Heron's own work in AutoCAD. Otherwise it frees at once, as before.
3. **The job of a killed chat is ended.** Its `end` never came, so with Publish off the add-in went on stopping
   the modeller's own Ctrl+S until AutoCAD was restarted. The plug-in now ends it itself, once AutoCAD is in no
   command and no AutoLISP (what the chat typed runs on without it, and stays watched until then). A new job from
   the same server process ends it too: every server since 1.8.0 runs one job at a time, behind one lock.
4. **The refusal says how to get in.** Same start and same `InUse`; then how long ago the other chat used it,
   that it frees itself after 3 quiet minutes, and Free this AutoCAD / `HERONFREE`. While a job runs it says that
   instead. The server adds the same help to the short refusal of a plug-in of 1.10.0 or older.
5. **A chat lets go of its own hold: `autocad_use_autocad(release=true)`.** Level **Read**: it touches no drawing,
   and it is the tool that answers when Heron cannot say which AutoCAD is meant. The plug-in frees only the hold
   of the chat that asks, never another's, and not under that chat's own running job. Freeing **another** chat's
   hold stays the modeller's alone, in AutoCAD: a chat that could do it would undo the rule. A new tool was not
   added; one more optional parameter says it.

## D-164 - Several AutoCADs at once: each is reached by its own process, and named so the modeller can choose

**Decided:** 2026-12-26 (#346: "if I open 2 or 3 AutoCADs it does not work properly"). Extends D-49,
which stands: **Heron never guesses which AutoCAD, and never moves to another by itself.** **Status:** in force.
Tested offline with two and three stand-in AutoCADs, real Windows processes; **nothing was run in AutoCAD**
([NEEDS-CHECKING](NEEDS-CHECKING.md) group BS).

1. **Why only one worked.** Windows answers "the running AutoCAD" with the first one started, and lists the
   others only by their *saved* drawings. A second AutoCAD with only `Drawing1.dwg` was on no list: it could be
   picked, and then every call failed. Now the plug-in lists its own AutoCAD in Windows' running objects as
   `Heron.AutoCAD.<process number>` on connect (`Bridge/RunningObject.cs`; Visual Studio does the same) and
   takes it off on disconnect. The server asks for that name first, then the two old ways, and checks the
   process number each time. If Windows refuses the listing, connecting goes on and the log says so.
2. **A busy AutoCAD no longer blocks another.** The first one with a dialog open used to fail the job of the
   picked, free one. "Busy" is now said only when the picked one is not found any other way, and a busy
   AutoCAD is no longer reported as having no drawing open.
3. **An AutoCAD that is gone is not counted.** One that crashed leaves its address file; Windows gives its
   number to another program, and one AutoCAD read as two. The file now carries when its process was created.
   For a file from an older plug-in the server must be sure: the process is newer than the file and is not
   AutoCAD. Such a file is deleted.
4. **The choice can be made.** The refusal and `autocad_use_autocad` name each AutoCAD by its year and the
   drawing in front ("AutoCAD 2027 with Plan.dwg in front (process 4242)"), asked of each plug-in only then.
5. **A job stays where it began**, whatever is connected or disconnected meanwhile. One picked for the chat
   still stops the job when it is disconnected (D-49). Undo Heron's last change is refused in another AutoCAD
   than the one it was made in: two can both show `Drawing1.dwg`, and the UNDO would take the modeller's work.
6. **Moving on lets go.** A chat that picks another AutoCAD lets go of its own hold on the one it leaves.
7. **Administrator.** The address file says whether that AutoCAD runs as Administrator; Windows keeps it apart
   from a chat that does not. The refusal and `autocad://diagnose` say so.

8. **The address is written once the pipes are there.** The plug-in wrote its address file and left opening the
   pipes to .NET's shared worker threads. With all of those taken (another add-in, a loaded PC) a chat found the
   address and no pipe, for 5 seconds and more in the tests. The pipes are now opened first, so a chat that finds
   the address can always connect. Answering it still needs one of those threads, as before.

**Older parts.** An older server works with this plug-in as before. With a plug-in of 1.10.0 or older, a second
AutoCAD still needs a saved drawing open; the refusal says so and says to update.

## D-163 - The preview's size fits the drawing, an empty answer is proven, and a sheet tab opens with no padlock

**Decided:** 2026-12-26, for #315, #345, #318, #329, #344 and #319. **Status:** in force; refines D-102, D-151,
D-154 and D-157. Tested offline only; **nothing was run in AutoCAD** ([NEEDS-CHECKING](NEEDS-CHECKING.md)
group BR). Server only: no plug-in change, and every plug-in the server took before still works.

1. **The picture size is chosen for the shape (#315).** By width alone an A1 landscape sheet at 1200 went on
   1200 x 1600, half blank. Now the area is known first and the size is **the smallest picture in which the
   area itself is at least `width_px` wide; when none is, the one that gives it the most pixels**, less blank
   first (`_picture_size`, pure). A size with a side over twice `width_px` (and over 1600) is passed over, so
   a big size a modeller added to the plotter is not taken unasked. The current view's shape is SCREENSIZE.
   Shape not known (a 3D extents preview, nothing measured): the nearest width, as before.
2. **"Nothing drawn" only when it is known (#345).** With no box in PEXTMIN/PEXTMAX the plug-in's own
   measurement was never asked. It now is, for the extents and for the off-window warning, and that box is
   plotted as a window (`extents_note`). Neither: "could not be measured". "Nothing drawn" needs AutoCAD's own
   count of the layout's block to say so. Why AutoCAD held no box is **not known**. So the picture is read
   too: one colour all over is said (`window_warning` for a window, else `blank_note`), whatever the extents.
3. **A sheet tab opens at VIEW level (#318): `autocad_show(layout=...)`.** A parameter, not another tool: it is
   the same act, and `handles` with `layout` shows objects on that tab. It needs the connection and no padlock,
   like a zoom, because nothing drawn changes. It sets CTAB and reads CTAB back; COM's ActiveLayout can lag it
   (D-125, #39) and is never believed. A wrong name lists the tabs. It is not a Change: no Keep question, the
   checked drawing and units stand, and Heron's last change stays undoable by its mark; like every View job it
   counts as one view step (D-143), so an unmarked undo refuses instead of undoing the tab.
4. **A preview is not a render (#329).** On the Model tab with DEFAULTLIGHTING 0 or SUNSTATUS 1 the answer names
   the visual style the plug-in reads and says not to judge the light from the picture. Which styles do follow
   the sun in a plot is not known; none is promised to.
5. **Close-ups stay one plot each (#344), and a 3D view stays a plot (#319).** One big plot cut in pieces needs a
   picture about twice as wide for the same readable text. The plotter's sizes seen so far end at 1600 across,
   a bigger one is made by hand in the .pc3, and COM cannot add it (D-102); a smaller one would lose the
   text the close-ups are for. Where the seconds go is not known, so the answer now gives `plot_seconds`,
   AutoCAD's plotting time for each picture, to decide on.

## D-162 - The count names what it counted and never says whose it is; one undo reason, one undo instruction

**Decided:** 2026-12-26, for #302, #310, #327, #337 and #338. **Status:** in force. Tested offline only;
**nothing was run in AutoCAD** ([NEEDS-CHECKING](NEEDS-CHECKING.md) group BQ).

1. **"Erased while this job ran", never "the job erased" (#302).** The plug-in counts every object event in
   every open drawing while a job runs. AutoCAD does not say who asked for one, and an ERASE a job sent looks
   like one the modeller typed, so nothing is split off or left out: a real erase hidden is worse than one too
   many. Instead the texts are true. The erase box, the notes and the progress line say what was erased *while
   the job ran*; the box says bringing back takes in the modeller's own erase too; no note orders Ctrl+Z, which
   takes back AutoCAD's newest step, perhaps the modeller's. **This supersedes the box's words in D-50 and
   D-136**; what each button does is unchanged, and so is when it is asked.
2. **The changed and erased objects are named (#310, #338).** Type, up to ten handles, and the command AutoCAD
   was in (`heron_objects`, beside `heron_changes`, which is unchanged; the first line gets "Changed: ..." and
   "Erased: ..."). A type with no plain word keeps AutoCAD's own name. An object that cannot be named is still
   counted, and the names always add up to the count or are not said. When the count is above the tool's own
   number, the job only writes a file, or it is a command or AutoLISP (no number of its own), the line says so.
   **The cause of the extra counts is not known**: why a save or a publish counts changes, and what second
   object goes with a viewport. The names will show it the next time; until then both issues stay open.
3. **An object is its drawing and its handle.** Two open drawings use the same handles, and the count was kept
   by handle alone: an object made in one drawing hid the erase of its namesake in another. Also, an object
   changed, erased and brought back in one job is counted as changed again; it used to drop out.
4. **The undo rule stays; the refusal gives the one reason (#327).** AutoLISP that counted 0 objects may have
   changed a layer, a style or a setting, which are not counted, so `autocad_undo_last` is still refused after
   it. It now says which job came after Heron's last change, and when, not a list of everything it could be.
   `autocad_activity` says the same in `undo_last.why`.
5. **One undo instruction (#337).** One sentence, used in both places: look at the drawing, press Ctrl+Z one
   step at a time until the job's work is gone, and stop there. It promises no number of steps: `run_lisp` puts
   its settings back after its undo group closes. The "Outcome unknown" messages themselves (a busy AutoCAD, a
   plug-in that did not answer, a boundary trace, a layer merge, attribute writes) no longer say "one Ctrl+Z
   reverses it": the first line above them gives the instruction, and with Heron's mark held it is UNDO > Back.
   After a command, AutoLISP or a save the line no longer says that Ask to Keep would have put a mark down,
   because it would not have.

## D-161 - A parameter the tool does not have is refused, never dropped

**Decided:** 2026-12-26 (#314). **Status:** in force. Tested offline only, through a real MCP client
([NEEDS-CHECKING](NEEDS-CHECKING.md) group BP).

The MCP SDK drops a parameter a tool does not have and runs the call without it. `autocad_list_layers`
with `pattern="E-*"` listed every layer as if the filter had been used, and `autocad_delete_entities`
with `dryrun=true` would have erased for real.

1. **One check for every tool** (`core/inputs.py`), on the raw arguments, before the gate: nothing is sent.
   The answer is REFUSED, names the parameter, suggests the one probably meant (`dryrun`, `dryRun` and
   `dry-run` are `dry_run`) and lists what the tool takes. It never repeats a value, and the audit line
   holds only `bad_input`. It wraps the server's `call_tool`, which every mcp 2.x calls with the raw
   arguments; making the SDK's own models strict would give a developer's message and no audit line.
2. **Let through:** `_meta`, which a host may add, and `random_string` to a tool that has no parameters,
   which some hosts send because they cannot send none. The published schemas are unchanged.
3. **Steps are checked too**, before the first one runs, so saved commands and the palette are covered.
   Before, a step's unknown parameter failed only when its turn came, with the steps before it already
   drawn. Three things beside a step's `args` are refused as well, since they were dropped: a `dry_run`
   the tool has (the step ran for real), `args` and `arguments` together, and the arguments under
   another name in a step with no `args`. Any other key there is still taken as a note, a tool's own
   parameter included: a saved command that runs today may hold one, so refusing it is its own decision.
   Steps are read inside the sequence's own job, so there Heron says "Nothing was run".
4. **Not done:** unknown names *inside* the objects of a list. Most tools refuse them already; a batch's
   operations, a custom pattern's families, table cells, spline edits, text and dimension styles and a
   check list's checks still drop them. Refusing there could stop batches that people run today, so it
   needs its own decision.

## D-160 - Three defects from the fan-coil CAD blocks: a window preview in 3D, a black section face, one block to import

**Decided:** 2026-12-18. Found on 2026-12-06 (fan-coil CAD blocks, AutoCAD 2027) and, for the import,
on 2026-11-08; the owner's standing rule sends each Heron defect to its own change. **Status:** in force.
Tested offline only; **nothing was run in AutoCAD** ([NEEDS-CHECKING](NEEDS-CHECKING.md) group BO).

1. **A model-space window preview is taken from a plan view of the world (#299).** After
   `autocad_set_3d_view` sw_iso, `autocad_preview(area='window')` over world corners showed another part of
   the drawing; turning the view to top first gave the right picture. Now, in model space, when the screen is
   not a plan view of the world UCS, the preview saves the active viewport's view (direction, target, centre,
   height, width) and PERSPECTIVE, turns it to look straight down at the world (direction 0,0,1, target
   0,0,0, perspective off), reads back that it is plan, plots, and puts the view back in the same `finally`
   as the page setup. `view_note` says so; anything that would not go back is in `warning`. If the view will
   not turn to plan, it is put back and the window is **refused**: a picture of an unknown place is never
   given. **A UCS other than World and a twisted view are refused before anything changes**, naming the fix
   (`autocad_set_ucs mode='world'`, PLAN World, or `area='view'`): COM can set neither, nor put either back,
   without a command, and a preview sends none. Not changed: a plan view (as before), a sheet's window
   (always flat), `area='extents'` and `area='view'`. The visual style is left as it is: a 3D style is
   plotted as displayed, from above.
   Two differences from the hand workaround, each with its own live row: the target goes to 0,0,0 for
   the picture (BO14; `autocad_set_3d_view` never moves it), and the style is not set to 2D wireframe
   (BO15). The preview stays a read: the plug-in counts drawing objects only, and the view is a view-table
   record, so no Keep box (BO13). But the turn and the put-back are steps in AutoCAD's undo list, as a
   zoom is, so the preview counts one view step since Heron's last change (`gate.view_moved`, as D-143's
   View jobs do) and an unmarked "undo the last change" refuses instead of undoing the view (BO16).
   **This supersedes #218 item 4 for a model window:** out of plan its close-ups were skipped (D-102), and a
   turned UCS or a twisted view still plotted one picture. Taken from plan, the window's close-ups now split
   as in plan; a turned UCS or a twisted view is refused. The test that pinned the old behaviour was replaced
   by `tests/test_preview_window_3d.py`. Not done: `autocad_export(area='window')` makes the same
   `SetWindowToPlot` call (ROADMAP).
2. **A section's large cut faces can be given a pattern (#298).** A cut through a coil block (about
   1 m x 0.3 m) gave one SOLID hatch that prints black; by hand, every section hatch over 300,000 mm² was set
   to ANSI31 at scale 10. `autocad_section_plane` takes `large_cut_area` (drawing units squared),
   `large_cut_scale` and `large_cut_pattern` (default ANSI31). In the same job, once the section is a block,
   the plug-in gives every cut-face hatch bigger than the area that pattern at that scale
   (`Bridge/LargeCutFill.cs`, tested offline) and says `large_cut_patterned`. **The default is unchanged**:
   without the area every face keeps what AutoCAD's section settings give. No constant is hidden: the area
   and the scale are the modeller's (a scale is never guessed; an area without one is refused), so a metre
   or inch drawing works the same. A plug-in older than this ignores the setting, and the server warns.
3. **One block, or blocks of one size, import (#297).** `autocad_import_from_drawing(kind='blocks')` failed
   with "Incorrect SafeArray dimension". `object_array` gave pywin32 the `CDispatch` wrappers; a block
   definition is a COM collection, so its wrapper looks like a Python sequence, and pywin32 built the array
   nested when its first item was one (one block, or blocks holding the same number of objects; blocks of
   different sizes happened to pass). Reproduced offline with Windows' `Scripting.Dictionary`. Each object
   now goes as its raw IDispatch (`_oleobj_`), never a sequence, so the array is flat for every caller
   (hatch loops, groups, copies, this import).

## D-159 - AutoCAD 2020 gets its own build: net47 against 2020's reference, R23.1 only

**Decided:** 2026-12-13. Ajmal asked whether the MCP is supported on AutoCAD 2020; it was not (D-13 starts
at 2021), and he answered "Yes, add 2020". **Status:** in force. The add-in builds against `AutoCAD.NET`
23.1.0 with 0 errors and 0 warnings, and the bridge tests pass on the 2020 build; **nothing was run in
AutoCAD 2020** (no machine: [NEEDS-CHECKING](NEEDS-CHECKING.md) group BN is NO MACHINE).

**What changed.**
1. A fourth build, `net47`, against Autodesk's `AutoCAD.NET` 23.1.0 ("AutoCAD 2020 .Net API", whose floor
   is .NET Framework 4.7), in the add-in and the bridge. `build_plugin.SERIES` lays it out in
   `Contents/R23` with `SeriesMin` = `SeriesMax` = `R23.1`, so only AutoCAD 2020 loads it.
2. The same source compiled with no change: every AutoCAD call Heron makes exists in 2020's reference. A
   compile proves that and no more; what 2020 does with each call is for group BN.
3. The bridge tests also run on `net472`, the lowest the xUnit runner takes. NuGet gives that test build
   the bridge's `net47` build, the same file that ships in `Contents/R23` (checked by hash).
4. 2020 runs .NET Framework like 2021-2024, so the add-in's AssemblyResolve fallback for System.Text.Json
   and its helpers covers it unchanged. The output folder holds the same files as the `net48` one, and no
   Autodesk DLL.
5. The server is unchanged. `autocad_import_pdf` still refuses 2020: its `-PDFIMPORT` questions were
   checked for 2021-2027 only, and an answer to the wrong question lands as a command (D-106).

D-13 stays as it was; this widens it by one release.

**Not chosen.** AutoCAD 2019 (R23.0): a call new in 2020 would fail there at run time, not at build, and
nobody asked; on the [ROADMAP](ROADMAP.md). The 2021 build loaded in 2020: it was compiled against R24's
reference, so a missing call would show only in AutoCAD. `net48` for 2020: that name is the 2021-2024
build's and one project cannot build it twice; 2020 needs only 4.7.

## D-158 - A layer or layer state a tool makes is listed, so the plain line says DONE and names it

**Decided:** 2026-12-06, from a live run on plug-in 1.9.2 / server 1.11.1: three new layers
(XYZ_ARC_GRID_BUBBLE, _TEXT, _AXIS) each came back `"created": true` under **NOTHING CHANGED**, with
`heron_changes` all 0 and `before_after` empty; `autocad_list_layers` showed all three there (61 -> 64).
**Status:** in force. **Tested offline only; row BM1 is NOT RUN.**

**Why it happened.** The plain line (D-62) trusts a tool that lists every value it changed: written,
counted 0 by the plug-in, `before_after` empty, means nothing changed. The plug-in counts drawing objects
only; a layer is a table entry. `autocad_create_layer` listed the property changes of an existing layer,
but a new layer added no row, so its list was empty after a real write.

**What changed.**
1. A tool that makes or removes a table entry lists it as a row in `before_after`, in the shape layer
   states already used: `{"layer": name, "property": "layer", "from": "not there", "to": "created"}`.
   `autocad_create_layer` and `autocad_set_current_layer` list a new layer; `autocad_isolate_layers`
   lists the HERON-ISOLATE layer state it saves, and unisolate the one it deletes (an isolate whose
   layers were already as asked said NOTHING CHANGED after saving it).
2. `autocad_create_layer` on an existing layer it could not read first leaves `before_after` out: what
   it changed is unknown, and an empty list would claim nothing.
3. The plain line names what the tool listed when the plug-in counted no drawing object: "DONE - layer
   XYZ_ARC_GRID_BUBBLE created; no drawing object was added, changed or erased." At most three rows,
   then "and N more". Without a list it says what it said before.

NOTHING CHANGED still comes when the layer was already exactly as asked: then nothing is written.

**Checked and left as they are:** `autocad_create_styles`, `autocad_create_material` and
`autocad_drawing_setup` write and list no empty `before_after` after a write, so they already said DONE
(with care); `autocad_create_linetype` is Publish, which is never called NOTHING CHANGED;
`autocad_layer_states` and `autocad_merge_layers` already listed their table entries.
**Not chosen:** having the plug-in count table entries (a plug-in change needing its own live proof),
or never trusting an empty list (it is what makes a no-op honest).

## D-157 - Fixes from the live run of 2026-12-02: where a batch draws, separate hatch pieces, a first batch that never starts

**Decided:** 2026-12-02, in one cloud session, from the brief of the local session that played about 3,400
prepared steps through Heron's gate that day (a 3D house of 640 steps, a 23-sheet architectural set of 2,060,
a 13-sheet electrical SLD set of 372) on AutoCAD 2027, plug-in 1.9.0, server 1.11.0. Everything finished,
but only with workarounds in the step files. **Status:** in force. One PR, one commit per fix. **Tested
offline only; live rows BL1 to BL8 are NOT RUN.** BL4 and BL5 need the plug-in built from this change.

1. **A batch says where it draws.** `entmake` writes into the space in front, so after
   `autocad_create_layout(activate=true)` every later `autocad_batch_draw` landed on that sheet at model
   coordinates, invisible in its viewports. `draw_operations` (behind `autocad_batch_draw`,
   `autocad_make_shape`, `autocad_add_revision_cloud`, `autocad_add_centre_marks`) takes `space`: `model`
   by default, or `paper` for the sheet in front. With a sheet in front, a model batch sets TILEMODE 1,
   draws, and sets CTAB back to the sheet once the output says DONE (never while the LISP still waits:
   the rest would go to the other space); with a viewport active it draws as it is (model space through
   the viewport). A paper batch with a viewport active sets CVPORT 1 and puts the viewport back; with
   the Model tab in front it is refused before anything is sent. The answer names `space` and `layout`.
   The COM tools that take `space` (`autocad_draw_*`, `autocad_add_text` / `_mtext` / `_table` /
   `_hatch`, `autocad_add_dimension`, `autocad_insert_block`) already wrote to the named space whatever
   tab was in front; `autocad_add_solid` always writes model space. `autocad_add_centre_marks` keeps
   model space (where it finds its circles) and takes no `space`. **Not chosen:** DXF group 67/410 in
   each entity (whether `entmake` honours them from another space is not proven here), refusing a model
   batch with a sheet in front (the default must just work).
2. **One hatch per separate piece.** `autocad_add_hatch` put every boundary into one outer loop; several
   separate closed pieces were refused "Invalid input", answered OUTCOME UNKNOWN, and left an empty hatch
   on layer 0. Outlines each closed on their own (closed polylines with their arcs, circles, whole
   ellipses) are now nested by point in polygon (`acad/hatch_loops.py`), never by bounding boxes (a
   U-shaped ring's box holds a piece that is not inside it): depth 0 is a hatch of its own, depth 1 its
   island, depth 2 a hatch again (AutoCAD's Normal island style). Anything else (lines or arcs that join
   into one outline, a spline) is one loop as before. A refused loop erases the hatches begun in the call
   (`discard_new`, #191) and the refusal says nothing was kept; the plug-in counts an object made and
   erased in one job as never made, so the plain line is REFUSED, not OUTCOME UNKNOWN.
3. **LAYOUTCREATEVIEWPORT with Changes; numbers for set_variable.** The brief asked to allow it in
   `autocad_set_variable`. That tool stays **Admin**: `core/risk.py` holds that a tool's level is a property
   of the tool and never moves with what a caller writes. The harmless setting goes on
   `autocad_drawing_setup`'s fixed list instead (`new_layout_viewport`, D-28), which needs only Changes.
   AutoCAD keeps it in its own settings, not in the drawing, so Undo or Discard does not put it back (as
   OSMODE). `autocad_set_variable`'s `value` takes a number as well as text (0 failed the schema).
4. **The full media name.** Both matchers (`document._match_media` and the plug-in's
   `SheetMath.MatchMedia`) put the orientation after the paper name before looking for the exact name, so
   `ISO_full_bleed_A1_(841.00_x_594.00_MM)` with create_layout's orientation never matched. The exact name
   is now looked for without the orientation word; a full name a plotter does not offer word for word
   matches on its size words (the variant words left out), the way round its own dimensions say.
5. **A first batch that never starts.** The first batch on a fresh drawing right after `autocad_zoom` (or a
   CTAB set by `run_lisp`) timed out at 60 s with nothing drawn, twice; replayed, it ran at once.
   *What is known:* the plug-in types the batch with `SendStringToExecute` and answers "typed" when it is
   queued, not when it runs; the batch's first piece opens its output file before anything is drawn.
   *Not known:* why AutoCAD did not pick the input up then; it cannot be found without AutoCAD and is not
   guessed. *Defensive fix:* every piece is guarded. The first runs only while the batch's go file
   (`<output>.go`) exists and sets `*heron-tok*`; every drawing piece and the end run only under that token
   (the pieces that only fill `*heron-p*` draw nothing and are not guarded: the check would not fit beside
   a long text's piece, and typed input runs in order, so a called-off try's pieces never land between a
   retry's). No output file 15 s after typing: the go file is deleted (the try is called off and can
   never draw), and after 0.5 s for a piece already past its check, the batch is sent once more with its
   own token; `retried` says so. Never started twice: refused as nothing drawn, and a sheet moved for the
   batch is put back. The plug-in now also posts an empty message to the main thread after typing
   (`IdleQueue.Nudge`), as queued work already does so as not to wait for a mouse move. BL5 records which
   part cured it.
6. **Preview of a named tab.** `autocad_preview` plotted the tab in front only; a window in model
   coordinates with a sheet in front plotted paper space there, blank, with no word. `layout` takes
   'Model' or a sheet: another tab is put in front by CTAB for the picture and the first put back (the
   plug-in already leaves a tab switch's viewport events out of its count, D-125, so it stays a read). A
   window that misses the plotted space's EXTMIN/EXTMAX (a sheet: PEXTMIN/PEXTMAX; these are only ever
   too big, #269) gets `window_warning`. **Not chosen:** `Plot.SetLayoutsToPlot` without a switch (the
   extents and the measured box read the tab in front).
7. **A table's real size.** AutoCAD grows rows past `row_height` for wrapped text and the cell margins,
   so items stacked at position minus rows x row_height overlapped. `autocad_add_table` rebuilds the table
   (RecomputeTableBlock) and answers its bounding box as built (`extents`), `width`, `height`,
   `planned_height` and `grew`.
8. **The other-session refusal.** Kept, but its sentence now names the drawing checked and the one in
   front (or says it is the same name in the new session) and says: call autocad_status now. Why the
   epoch or pid differed in that run is not known from here; BL8 plays the case that gives it.

---
## D-156 - A wipeout is made by the plug-in, never typed; a section plane's setting AutoCAD refuses is named

**Decided:** 2026-12-03, after the owner hit #291 and #292 on AutoCAD 2027 and said "we need to fix
that". **Status:** in force. **Supersedes [D-38](#d-38---a-wipeout-is-typed-because-automation-cannot-make-one)**
for `autocad_add_wipeout`. **Run live 2026-12-03 on AutoCAD 2027** with a test build of this plug-in: AH14 (a wipeout tile), AH22 and AH23 PASS, and the #291 outline made its wipeout (G5 in part); G5 as a whole and G6 NOT RUN.

- **#291, the wipeout.** Typing `_.WIPEOUT` with `_non *x,y` corners and a closing blank line made no
  wipeout on any live try (the audit log has one failure on 2026-11-24 and one on 2026-12-03, and no
  success). Why AutoCAD did not take the typed lines was not found; it no longer matters. The tool now
  hands the corners to the plug-in's new operation **`add_wipeout`** (Change): `new Wipeout()`,
  `SetFrom(Point2dCollection, Vector3d.ZAxis)` with the first corner repeated at the end, as WIPEOUT
  stores its frame, appended to the space the server names. The server still picks the space as
  before (model on the Model tab or in an active layout viewport, else the layout) and still checks a
  boundary polyline. Layer and colour are set by the plug-in; WIPEOUTFRAME and `erase_boundary` stay
  COM calls inside the same undo mark. The outline is checked twice: by the server (`wipeout_corners`)
  and by the Bridge (`WipeoutCheck.Outline`, tested offline). **There is no typed fallback**: with
  `--no-bridge`, or a 1.9.x plug-in that does not know `add_wipeout`, the call is refused in plain
  words ("Update Heron so both sides match"). Nothing is typed, so the typed-text safety check for the
  wipeout (D-133's list) no longer applies; its tests now check that nothing is typed.
- **#292, flat views and sections.** The plug-in log of 2026-12-03 shows every `flat_views` call
  failing in `SectionSettings.SetVisibility` inside `NewSection`, before anything was cut. AutoCAD's
  own section settings (COM `IAcadSectionTypeSettings`) have no on/off switch for the **intersection
  boundary** (the cut outline is always drawn), and Heron switched it off for a flat view. `NewSection`
  no longer sets it; `Generate` already throws the boundary away when nothing is cut. The foreground
  switch is gone too (a 2D section has no foreground lines). Each remaining setting goes through
  `Setting(what, needed, ...)`: when the lines it governs are kept (background, hidden lines, a cut's
  hatch, tangency lines when asked) a refusal stops the job and **names the setting**; when they are
  thrown away anyway, the refusal is logged and the job goes on. Making the section plane and
  `GenerateSectionGeometry` are named in the same way. `autocad_section_plane` uses the same
  `NewSection`, so it had the same fault and has the same fix.
- **Not claimed:** older AutoCAD versions (2021-2026: AH16 NOT RUN), the UCS / snaps / viewport cases
  of G5, or G6. A refusal from a later step now names the step and logs the full error.

## D-155 - Release v1.9.0: plug-in 1.9.0, server 1.11.0; the reads after 1.8.1 are named for plug-in 1.9.0

**Decided:** 2026-11-24, when the owner asked for the release ("do the realese also") after waves 1 to 3
(D-127 to D-154). **Status:** in force. Prepared in one PR; the tag and the GitHub release are made by the
parent session after it merges. **Nothing in this release has been run in AutoCAD**: every change since
1.8.1 is tested offline only, and its live rows are NOT RUN. **Not code-signed**, by the owner's decision
(#164, D-99).

- **Versions.** The plug-in goes to **1.9.0** (`autocad/Directory.Build.props`) and the server to
  **1.11.0** (`pyproject.toml`, `autocad_mcp.__version__`, the MCP server's own version): both changed
  after 1.8.1, the plug-in with new operations (the reads below, `merge_layers`, `write_attributes`,
  `retarget_pack_paths`, the 410 filter, the no-op abort), so each takes a minor step. The tool count is
  200 (`autocad_lengthen` is new).
- **The reads are named.** The reads in one go that came after 1.8.1 sat in `bridge.NEWER_READS`, "in a
  release whose number is not known yet". They ship in plug-in 1.9.0, so they move to `bridge.READS_1_9`
  with `READS_1_9_SINCE = "1.9.0"`: `block_references`, `block_definitions` (D-127), `entity_lengths`,
  `entity_texts` (D-134), `block_attributes` (D-138), `entity_properties` (D-145) and `layer_objects`
  (D-147). The space filter (DXF 410) on these reads (D-151, D-154) is 1.9.0's too. `NEWER_READS` stays,
  empty, for reads that come after 1.9.0.
- **What the manifest says.** `tools/export_capabilities.py` gives each tool that reads through the
  plug-in the newest release among its reads: `faster_from: "1.9.0"` for a tool using a `READS_1_9` read,
  or a space filter pair `[410, ...]` in its code (the extents preview); `"1.8.0"` (`READS_SINCE`) for the
  others; none while a read is in `NEWER_READS`. `docs/TOOL-CATALOGUE.md` says "(from plug-in 1.9.0)".
- **The fallback is unchanged (D-114).** A 1.8.x plug-in, or one without the operation, is still asked;
  it says it does not have the read (or refuses 410 as the read's own refusal), and `faster_read` answers
  None. For the seven reads the tool then reads over COM with the same answer. The extents preview is
  the exception: it then frames EXTMIN/EXTMAX (PEXTMIN/PEXTMAX on a sheet) as before 1.9.0, which can
  still reach an erased object, so that fix (D-151, D-154) needs plug-in 1.9.0. The round trip is not skipped for a plug-in older
  than 1.9.0: one built from source between 1.8.1 and 1.9.0 says 1.8.1 and has some of these reads, and
  the live rows that compare the two paths would then see only COM.

## D-154 - A sheet's extents preview measures the sheet through the plug-in, its own overall viewport left out

**Decided:** 2026-11-23, by session S23 of the 2026-11-23 wave, for issue
[#281](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/281) (found by S22 under D-151). **Status:** in
force; extends D-151 from model space to sheet layouts and keeps D-114's COM fallback. Tested offline only
(`tests/test_preview_sheet_extents.py`; the plug-in change is built, not run); live row AM9 NOT RUN.
**Needs the plug-in built from this change**; an older one previews a sheet as before.

- **The gap.** PEXTMIN/PEXTMAX go stale the same way EXTMIN/EXTMAX do (they shrink only on ZOOM Extents or
  All). D-151's 410 filter can measure a sheet, but every sheet holds one viewport of its own: the overall
  paper-space viewport, the view the modeller zooms and pans. Its box is the screen, not the sheet, so a box
  with it in would be wrong both ways (bigger when zoomed out, pulled to the view when zoomed in).
- **The rule.** Leave out that one viewport, keep everything else on the sheet. PEXTMIN/PEXTMAX leave it out
  too, so the two boxes compare like for like. The floating viewports stay in: their frames and the model
  they show are on the sheet. The plug-in's `entity_extents` takes `leave_out_layout_viewports`: a viewport
  that is first in its layout's `GetViewports()` (AutoCAD keeps the overall one first) or is number 1 (the
  overall one of the sheet on screen) is counted but not measured, and the answer says
  `"layout_viewports": "left out"`. The selection is AutoCAD's own `SelectAll` with `[[410, <sheet>]]`, as D-151.
- **The preview.** On a sheet `_extents_box` reads PEXTMIN/PEXTMAX and asks for that read with the sheet's
  own name. A layout name is a wildcard pattern in a filter (a comma splits it, a dot matches any
  punctuation), so each of `#@.*?~[],` and the backquote itself is escaped with a backquote; not tested in AutoCAD
  (AM9 asks for one such name by eye). Then exactly D-151's rule: only a box well inside (an edge more than
  1 % in) is used, plotted as a window, with an `extents_note` naming PEXTMIN/PEXTMAX and the sheet. A box
  that agrees or is bigger (a frame on a frozen layer) changes nothing.
- **Fallback.** No plug-in, or one older than 410: `faster_read` answers None, PEXTMIN/PEXTMAX as before.
  A plug-in with 410 but built before this change ignores the flag, so its box would hold the screen's
  viewport: its answer lacks `layout_viewports`, so it is not used. The echo is the version check, as
  `count_entities`'s `"space": "model"` is (#193).
- **Not chosen:** leaving out every viewport (a sheet of viewports alone would then measure as nothing),
  plotting the layout's paper instead of extents (that is not what `area='extents'` asks), a wildcard type
  filter `~VIEWPORT` (the same loss), and a ZOOM Extents first (it changes the modeller's view, D-151).

---

## D-153 - A get of a member the object lacks is asked about once, only after it failed, and answered at once; a busy one is still asked again

**Decided:** 2026-11-23, by session S23 of the 2026-11-23 wave, for issue
[#280](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/280) (found by S22 under D-149). **Status:** in
force; does for gets what D-149 did for sets, and narrows D-100's reading of pywin32's get error the same
way. Read in the code and pywin32's `dynamic.py`; no AutoCAD here. Tested offline only
(`tests/test_member_missing.py`); live rows AL10 (measured by the runner) and AL11 NOT RUN.

- **The gap.** pywin32's late-bound `__getattr__` answers a member it cannot resolve with
  `AutoCAD.AcDbLine.Radius` (`<owner>.<name>`): `GetIDsOfNames` failed, and pywin32 drops why. A busy
  AutoCAD and a line that has no Radius read the same, so `is_dispatch_failure` took both for busy: a tool
  bug that read a missing member was asked again for ten seconds, the pointer dropped each time, then
  "Lost the COM connection".
- **Now.** `connection.check_member_gets` wraps `win32com.client.CDispatch.__getattr__` once, at import.
  **A get that works is not looked at** (one Python frame, no COM call): the diagnosis runs only in the
  `except` of a get that already failed, never before one. Only pywin32's own `<owner>.<name>` message,
  for that name, is looked into (`errors.explain_get_failure`); a dunder name (pywin32 gives just the
  name) or Python's "has no attribute" goes up as it is. The object is asked for the name's id once:
  `DISP_E_UNKNOWNNAME` / `DISP_E_MEMBERNOTFOUND` is the new `MemberMissing` ("AutoCAD has no property or
  method 'Radius' on this object (IAcadLine) ... was not busy"). Busy, a dead pointer, an id found after
  all, or anything unclear: pywin32's error goes up as it is, retried exactly as before. The get is never
  re-run here (the retry loop does that, as before).
- **`MemberMissing` is an `AutocadError` and an `AttributeError`.** So `hasattr` is False and
  `getattr(obj, name, default)` gives the default, as before; `is_dispatch_failure`, `is_retryable` and
  `is_busy` are all False for it, so `_with_retry` gives it at once, keeps the connection, and after a
  write began it is a plain error, not "Outcome unknown". While AutoCAD is busy, `hasattr` is False and a
  default is taken exactly as before (D-100's rule for those fallbacks is unchanged).
- **The cost of a miss.** `getattr(entity, "Closed", False)` over a thousand lines would ask AutoCAD a
  second time for each. So a name `GetIDsOfNames` itself said is not there is remembered per kind of
  object (`_username_`, e.g. `IAcadLine`; an interface's members never change), at most 1,024 pairs, and
  the next miss is `MemberMissing` with no COM call. An object of unknown kind (`<unknown>`) is never
  remembered. A busy miss is never remembered.
- **Callers checked.** `_with_retry`; the hatch fallback in `draw.py` (`AddHatch` always exists on a
  space, and a busy `AddHatch` still reads as a dispatch failure: unchanged); every `raise_if_busy` (it
  never counted this error); the `except AttributeError` and `getattr` default readers (unchanged, it is
  an AttributeError); `except AutocadError` fallbacks now also take a missing member, as they take
  `PropertyRefused`. The offline stand-in `win32com.client.CDispatch` gains a pywin32-shaped
  `__getattr__` so the install itself is tested on Linux.
- **Not chosen:** asking for the id before every get (doubles every COM read), telling the two apart by
  the words (there is nothing in them), and leaving it as it was (the issue: a bug read as a crash).

---

## D-152 - Hidden lines in a flat view are the difference of two passes; a jogged section is laid out leg by leg

**Decided:** 2026-11-23, by session S19 of the 2026-11-23 wave, for issue
[#171](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/171) (left out of D-95 on purpose). **Status:** in
force; extends D-95. Every new .NET call compiles for all three AutoCAD builds; none is tried in AutoCAD yet.
Tested offline only (`ObscuredLinesTests.cs`, `JoggedSectionTests.cs`, `tests/test_model_views.py`); live rows
AH17-AH20 NOT RUN.

- **Hidden lines: two passes and the difference.** `GenerateSectionGeometry` gives visible and hidden
  background lines in one list. With `hidden_lines=true`, `flat_views` generates each view twice from a
  temporary section plane, hidden lines off (`SetHiddenLine(..., false)`, today's view) and then on; a line of
  the second pass that the first does not cover is a hidden line (`Bridge/ObscuredLines.cs`). "Covers" is
  measured in the view's own 2D (right, up), so a hidden edge straight behind a visible one is not drawn twice,
  as a draftsman draws it: nine probes along each line, never at its ends (a hidden edge usually runs from one
  visible edge to another), and the line is hidden when more than half are farther than a ten-thousandth of
  the view's size (0.2 mm on a 2 m spool, so a pipe's bore stays apart from its wall) from every visible line.
  Visible curves are measured against 256 points along them (a straight line by its ends, a polyline by its
  corners), in a grid of cells so a big view stays quick. A line split differently in the two passes is still
  covered.
- **Where they go.** Inside each view's block, on their own layer (`hidden_layer`, default `HIDDEN`), colour
  ByLayer, so the layer can be frozen or plotted lighter. A layer made for them gets the HIDDEN linetype,
  loaded from acadiso.lin (metric drawing) or acad.lin if missing. A layer already there keeps its settings;
  if its linetype is Continuous the hidden lines carry HIDDEN themselves, so they still show dashed. The
  visible lines stay on layer 0, ByBlock, as before. Off by default: then the plug-in is asked exactly what it
  was asked before and answers the same. An older plug-in ignores the option, so the server warns when the
  answer has no `hidden_layer`.
- **A jogged section line.** `section_plane` with `jogged=true` takes the corners of a section line in plan
  (three to fifty), each leg a vertical cut, and sends them as `section_line` - never as `points`, so an
  older plug-in refuses it (no points) instead of cutting a plane through the first three corners. AutoCAD's
  `Section` takes every corner; the viewing direction is square to the first leg (left of it, or
  `look_towards`). How the 2D section is laid out is the drafting rule for a section on more than one plane
  (ISO 128-44): every leg is turned flat beside the one before, at true size, in the order walked; a **jog**
  (a leg within 1 degree of the viewing direction) is not drawn and takes no width. So parallel legs read as
  one straight section, exactly where a projection puts them, and a leg at an angle is turned into the
  drawing plane round its corner. Each leg's move is rigid, so circles stay circles and hatches move with
  them. The first and last legs reach on past their end corners, as a section plane's cut does.
- **Where AutoCAD puts a jogged section's lines** is not documented either, so, as in D-95, they are laid out
  by what they are found on (`Bridge/JoggedSection.cs`, `Where`): all on legs (`plane`), each turned flat by
  its leg; all flat at one level (`flat`: AutoCAD laid them out itself), only moved; neither (`spread`), each
  put on the leg it lies on or is seen beyond (the nearest drawn leg in front of it, along that leg's view)
  and projected onto it there. A line on a jog is left out and counted (`left_out_on_jogs`); one behind no
  leg is dropped and counted (`dropped`).
- **Refused.** A line that walks back across the view (seen from the side it looks at), which would draw
  over itself: make it two sections. A leg straight back on itself, two corners the same in plan, and a
  `look_towards` on the first leg's line.

Rejected: telling hidden lines apart by their linetype or layer in the section settings (the settings have
one linetype and layer for all background lines, hidden or not); comparing the two passes' lines by exact
end points (a line can come back split differently); projecting every leg of a jogged section onto one plane
(an angled leg would be foreshortened, and a hatch cannot be projected); drawing the jogs as a narrow strip
(a drawing office does not show the jog in an offset section).

---

## D-151 - An extents preview in model space measures the objects through the plug-in when EXTMIN/EXTMAX are stale

**Decided:** 2026-11-23, by session S22 of the 2026-11-23 wave, for issue
[#269](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/269) (found by S16 under D-141). **Status:** in
force; finishes what D-141 left ("not done: measuring the extents afresh") and keeps D-114's COM fallback.
Tested offline only (`tests/test_preview_fresh_extents.py`, Bridge `EntityReadsTests`); live row AM8 NOT
RUN. **Needs the plug-in built from this change**; an older one previews as before.

- **The gap.** EXTMIN/EXTMAX shrink only on ZOOM Extents or All, not on a regen as D-102 assumed. After an
  erase, `autocad_preview(area='extents')` could still frame the erased object: `plotted` far too big, the
  sheet small in the picture, and the close-ups of D-141 split the wrong box.
- **The plug-in's filter takes a space.** `EntityFilter.Parse` (Bridge `EntityTally.cs`) now takes DXF
  410 with a name ("Model" or a sheet's name), beside type, layer, block name and colour. The plug-in
  already selects with AutoCAD's own `SelectAll(filter)`, which knows 410, so the Addin is unchanged. An
  empty or non-text space is refused, as an empty layer is.
- **The preview.** In model space, in a plan view of the world UCS (as before), `_extents_box` reads
  EXTMIN/EXTMAX and asks the plug-in's `entity_extents` with `[[410, "Model"]]`. **Only when the
  plug-in's box lies inside EXTMIN/EXTMAX with an edge more than 1 % of the bigger side in** are they
  taken to be stale: that box is `plotted`, the sheet check and the close-ups use it, the overview is
  plotted as a **window** over it (AutoCAD's own Extents plot would frame the stale box), and
  `extents_note` says so. A box that agrees, or a bigger one (an object on a frozen layer, which a plot
  leaves out, or a text box a little off), changes nothing: AutoCAD's Extents plot as before.
- **No plug-in, or an older one:** `faster_read` answers None (an older plug-in refuses 410 as its own
  refusal, which is an AutocadError there), so EXTMIN/EXTMAX are used exactly as before. No version
  constant was added: the refusal itself is the version check, as for NEWER_READS.
- **Not changed:** a sheet layout's PEXTMIN/PEXTMAX (the issue is model space; a sheet's box would hold
  its viewports, which needs its own thought), `autocad_get_extents`, and every other extents read.
- **Not chosen:** a ZOOM Extents before the preview (it changes the modeller's view, and the zoom is an
  undo step), and trusting the plug-in's box always (a frozen layer's object would stretch the picture
  the way #41 did).

---

## D-150 - eTransmit's packed copies point at the files beside them, rewritten by the plug-in in a side database

**Decided:** 2026-11-23, by session S18 of the 2026-11-23 wave, on issue
[#160](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/160). **Status:** in force; changes D-85's "the
saved paths are not rewritten"; tested offline only, live rows AD14 and AD15 NOT RUN. Needs the new plug-in.

- **Where.** The server copies each drawing it packs (the drawing and every xref drawing) into a new folder
  of its own (`heron-etransmit-...` in the user's temp folder) and asks the plug-in's new operation
  `retarget_pack_paths` (Publish, as `publish_pdf`) for each copy. The plug-in opens the copy as a side
  database (`Database.ReadDwgFile`, then `CloseInput`), never as a drawing on screen and never inside the
  modeller's drawing's lock or transaction, so the drawing on screen and its file are never touched. It
  refuses a file that is not a .dwg in such a folder, or one open in AutoCAD (`Bridge/PackPaths.cs`, tested
  offline). The pack is then written from the rewritten copies; the copies are deleted after.
- **What.** Each xref's `PathName`, raster image's and PDF / DWF / DGN underlay's `SourceFileName` becomes the
  bare file name when that file is in the pack, as eTransmit's "put all files in one folder". A name two
  different files share (a clash, D-85) keeps its path: which of the two it meant cannot be told from the name.
  One that was missing keeps its path too. Fonts (found by name already) and plot styles are not touched.
  A copy with something to change is saved in its own DWG version (`OriginalFileVersion`), through a new file
  put in its place; one with nothing to change is not saved. The answer and the report list every path set
  and every path kept, with why.
- **Fallback (D-114).** A plug-in without the operation: the pack is made as before, from the originals, and
  `paths.rewritten` is false with the reason. A copy the plug-in could not do, or whose answer never came, is
  packed from its original, as before, and named under `not_rewritten`. The modeller's stop or a padlock
  stops the whole pack before anything is written.

Rejected: rewriting the paths in the modeller's own drawing (its file is the one thing never to change), and
AutoCAD's transmittal COM library (still never tried here, D-85).

---

## D-149 - A property AutoCAD will not set is asked about once and answered at once; a busy one is still asked again

**Decided:** 2026-11-23, by session S22 of the 2026-11-23 wave, for issue
[#270](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/270) (found by S16 under D-141). **Status:** in
force; narrows D-100's reading of pywin32's set error, keeps D-100 and D-128 as they are. Read in the code
and pywin32's `dynamic.py`; no AutoCAD here. Tested offline only (`tests/test_property_refused.py`); live
rows AL8 (measured by the runner) and AL9 NOT RUN.

- **The gap.** pywin32's late-bound object answers every property it cannot set with
  `Property 'Item.CustomScale' can not be set.`: when the name is not in the object's type information
  and `GetIDsOfNames` fails, and when the put itself is refused. It drops the HRESULT both ways, so a busy
  AutoCAD and an object that simply has no such property read the same. `errors.is_dispatch_failure`
  took all of them for busy: asked again for ten seconds, then "Lost the COM connection", or "Outcome
  unknown: AutoCAD went busy" once a write had begun (#40, row D8).
- **Now.** `connection.check_property_sets` wraps `win32com.client.CDispatch.__setattr__` once, at
  import. A set that works is untouched. Only that one error is looked into
  (`errors.explain_set_failure`): the object is asked for the name's id itself. `DISP_E_UNKNOWNNAME` /
  `DISP_E_MEMBERNOTFOUND` is the new `PropertyRefused` ("AutoCAD has no property 'CustomScale' on this
  object ... was not busy"). With an id, the value is put once more (a property set twice to one value is
  the same set): taken, the set is done; refused with any COM error that is not busy or retryable, it is
  `PropertyRefused` with AutoCAD's own words. Busy, a dead pointer, or anything unclear: pywin32's error
  goes up as it is, so the retry loop asks again exactly as before.
- **`PropertyRefused` is an `AutocadError` and an `AttributeError`.** `is_dispatch_failure`,
  `is_retryable` and `is_busy` are all False for it, so `_with_retry` gives it at once, before or after a
  write. As an AutocadError a tool shows it as "Error: ..." and an `except AutocadError` fallback takes it
  like any plain refusal; as an AttributeError, the many places that read a refused set as "not there"
  (`_write`, `getattr` defaults) read it so still.
- **Callers checked.** `_with_retry` (retry and re-dispatch only for the busy case now), the hatch
  fallback in `draw.py` (a method call, not a set: unchanged), every `raise_if_busy` (it never counted
  this error: unchanged), the `is_retryable` checks in tools (a refused set now takes their fallback
  instead of being retried). A plain AttributeError with the set message and no object behind it (fakes
  in the tests) is still read as busy, as before. Gets are not changed: a missing member on a get still
  reads as D-100 says.
- **Not chosen:** telling them apart by the words (there is nothing in them), or by asking AutoCAD
  whether it is busy just after (it can be free a moment later, and a busy set would then be called a
  refusal).

---

## D-148 - Attribute writes are made by the plug-in in one transaction: only the planned cells, all of them or none

**Decided:** 2026-11-23, by session S20 of the 2026-11-23 wave, on issue #200 (rank 9 of #74), under
D-114. **Status:** in force; tested offline only, live rows NOT RUN (NEEDS-CHECKING Group BK).
`autocad_set_attributes` and `autocad_apply_attribute_sheet` write their planned cells with the plug-in's
new Change operation `write_attributes`; COM stays the fallback. The rules:
(1) **Only the cells the server planned (D-69).** The plan is made as before, from the read (D-138): the
cells the modeller changed, nothing else. The server sends each as [handle, tag, text]; the plug-in
writes exactly those, each setting every attribute with that tag on that block reference (the tag
matched exactly, as the COM loop's `==`), and puts text that is not left-aligned back on its alignment
point (`AdjustAlignment`, as COM's TextString does). Nothing to write sends nothing (no undo step, D-62).
(2) **One transaction, all or none.** A block gone since the read, a tag it no longer has, or an
attribute AutoCAD will not take (a locked layer) refuses the whole write: the transaction is aborted and
the answer is the plug-in's refusal, ending "Nothing was changed." Over COM, `autocad_apply_attribute_sheet`
lists such a cell under `failed` and writes the rest; that half-written sheet is what this move takes
away. A refused write is never made again over COM.
(3) **Only after a plug-in read.** The write is offered to the plug-in only when the plug-in read the
blocks (the tool holds `ComRefs` then). A read over COM means a block or attribute the plug-in is not
trusted for (D-138: multiline, constant, attributes and definition disagreeing), and COM writes it as
before. The plug-in also refuses, with the words `AttributeWritePlan.UseCom`, a multiline or constant
attribute, one holding a field (what .NET's TextString does to a field is not looked at yet, BK5), or more
than 100,000 cells; it has changed nothing then, and the server writes every cell over COM.
(4) **The same answer, the same job.** The answer is built from the plan either way, so a write that
lands gives the same text as COM's; the tools stay Change jobs in one UNDO mark, the operation is at
Change (the Changes padlock holds it, a Bridge test), and Keep or Discard counts AutoCAD's own events
(D-50), which BK2 compares live. A report that does not count every cell is "Outcome unknown".
(5) **Older plug-ins.** One without `write_attributes` (1.8.0, 1.8.1, or built before this) says so,
and the cells are written over COM by handle, as D-138 left them. The writes use D-147's
`_shared.faster_change`. Rejected: having the plug-in work out which cells changed (two copies of D-69's
rules), and writing over COM what a refused write left (the half-written sheet again).

---

## D-147 - The layer merge is read and made by the plug-in: one read, one transaction, all of it or none

**Decided:** 2026-11-23, by session S20 of the 2026-11-23 wave, on issue #199 (rank 8 of #74), under
D-114. **Status:** in force; tested offline only, live rows NOT RUN (NEEDS-CHECKING Group BJ).
`autocad_merge_layers` asks the plug-in's new Read operation `layer_objects` for the objects on the old
layers, and its new Change operation `merge_layers` to make the merge; COM stays the fallback for each,
as D-114 sets out. The rules:
(1) **The read: raw facts in COM's order.** The plug-in finds the objects the COM read finds, in its
order: each old layer's selection (the server sends the filters it selects with, the name's wildcards
escaped), then every item of every block definition but layouts and xrefs (`IsLayout`,
`IsFromExternalReference`, as COM's IsLayout and IsXRef), then every attribute of every block reference;
each as [handle, layer, where]. The server plans from these with the code it plans the COM read with
(`merge_targets`, `merge_counts`), so the preview (`confirm=false`) and the counts are the same either way.
As D-138, a block reference with an attribute on an old layer whose definition holds no attribute
definitions is not trusted (`unsure`): whether COM's HasAttributes lets the COM read see it is not looked
at yet, so the whole read goes to COM.
(2) **The change: one transaction, the server's plan.** The server sends the old layers, the new one and
the handles it planned; the plug-in moves exactly those. In one transaction: an old current layer gives
way to the new one, a locked old layer is unlocked, every planned object moves, then each old layer is
removed when AutoCAD's own purge (`Database.Purge`) says nothing uses it any more, or kept and locked
again. **One object that will not move refuses the whole merge**: the transaction is aborted and the
answer is the plug-in's refusal, ending "Nothing was changed." Over COM such an object is listed under
`failed` and its layer kept, with the rest moved; that half-done merge is what this move takes away. A
refused merge is never made again over COM.
(3) **The same answer.** The server builds the answer from the plan and the plug-in's report (which
layers it removed, which it kept and why, the old current layer) with COM's own rows and order:
the CLAYER row, one row per moved object, one per removed layer. A kept layer's reason is AutoCAD's own
words in the brackets of "AutoCAD would not remove it (...)": COM's error over COM, "it is still
referenced" from the plug-in's purge; only those words differ. A report that does not account for every
old layer, or moves another count, is "Outcome unknown" (the change is committed: it is said, not
redone).
(4) **The padlock, `confirm=true` and Keep or Discard are the tool's, unchanged.** The tool is still
a Change job, the merge still needs `confirm=true`, and it still runs inside one UNDO mark; the plug-in's
operation is at Change, so the Changes padlock holds it as it holds the COM writes (a Bridge test). Keep
or Discard counts what AutoCAD's own database events say the job changed (D-50), which a plug-in
transaction raises as COM's writes do (BJ2 checks the number live).
(5) **Fallbacks.** `layer_objects` joins `bridge.NEWER_READS`. A plug-in without `layer_objects`
(1.8.0, 1.8.1, or one built before this) reads over COM; one without `merge_layers` merges over COM,
each object looked up by its handle after a plug-in read. New helper `_shared.faster_change`: a change the
plug-in makes in one transaction, or None (no plug-in, older, no such operation) for the COM path;
the capability manifest calls it "when there", as `faster_read`. Rejected: a merge that moves
"everything on the layers" itself (two copies of the rules for what moves, and a plan the preview did
not show), and falling back to COM after a refused merge (the half-done drawing again).

---

## D-146 - Overkill may rebuild a polyline that goes back over itself, from its own vertices, when asked

**Decided:** 2026-11-23, by session S18 of the 2026-11-23 wave, on issue
[#159](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/159). **Status:** in force; changes D-84's "a
polyline is never broken or changed" for this one case; tested offline only, live row AD13 NOT RUN.

- **Asked for, never by default.** `autocad_overkill(tidy_polylines=true)` is OVERKILL's "optimize segments
  within polylines". Without it nothing about a polyline changes from D-84.
- **Only from its own vertices.** A vertex is dropped, never moved or added (`acad/overkill.tidy_polyline`):
  zero-length segments go, and a run of segments one after another on one straight line (or one circle)
  that goes back over itself becomes one segment from where it comes in to where it goes on. At an open
  polyline's free end, the end moves to the run's far end (an existing vertex). So the shape on paper is
  the same, drawn once, and a loose line erased as "lies on polyline" still lies on it.
- **What it leaves, with why:** a run that goes back over itself part way along (a spike, or the polyline
  coming in from the middle of the doubled stretch): one polyline cannot draw that without the doubling,
  and breaking it in two is not one safe step. Arcs going all the way round one circle; a closed polyline
  lying all on one line; an old-style 2D polyline; one whose width changes along it (read only for the
  polyline to rebuild, as the 2D edits read it, D-78). Segments far apart in one polyline lying over each
  other, and two polylines over each other, stay as D-84 lists them.
- **Same rules as the rest of Overkill:** listed first (`rebuild`, with the segments going and any new
  segment), the `plan_id` covers it, the confirm sets the same polyline's vertices and bulges again (same
  handle, its one width kept) inside the one undo step. A rebuild erases nothing, so on its own it brings
  no erase question (D-50).

Rejected: merging straight runs that only go one way (vertices in a straight line that draw nothing
twice), which the issue did not ask for and which would change polylines that are not doubled; and
breaking a polyline in two where it doubles back part way along.

---


---

## D-145 - The standards check's object facts are read by the plug-in in one go; the rules stay in Python

**Decided:** 2026-11-23, by session S20 of the 2026-11-23 wave, on issue #196 (rank 5 of #74), under
D-114. **Status:** in force; tested offline only, live rows NOT RUN (NEEDS-CHECKING Group BI).
`autocad_check_standards`' entity rules (nothing on layer 0, ByLayer colour, ByLayer linetype,
overlapping dimensions) ask the plug-in's new Read operation `entity_properties`; COM stays the
fallback, as D-114 sets out. The rules:
(1) **Raw facts, one loop.** The plug-in selects all of the drawing as the COM selection does
(`Editor.SelectAll`, no filter) and sends, per object in the order selected: handle, class (COM's
ObjectName), layer, colour as COM's Color number, linetype (COM's Linetype: `ByLayer`, `ByBlock` or the
name) and, only for a class whose name holds the text the server sends in `box_classes`
(`Dimension`, only when `forbid_overlapping_dimensions` is asked), the x and y of its
`GeometricExtents` corners (COM's GetBoundingBox, as D-114's `entity_extents`; null when it has none).
The server turns each row into a stand-in with COM's property names (`standards.PluginEntity`), and
one loop (`standards.entity_rows`) reads COM objects and stand-ins alike. The rules (`standards.check`)
are not touched.
(2) **The cut-off from the same loop.** The server asks for `max_entities + 1` objects: the loop sees
the one past the cut-off and says "Only the first n objects were read" (and `passed: null`) itself,
either way. The plug-in counts the rest without opening them and sends `total`; an answer whose rows
are not `min(total, limit)` is not used.
(3) **Read over COM when not sure.** A colour that is not an AutoCAD Color Index number (a true
colour, a colour book; .NET's `ColorMethod` other than ByLayer, ByBlock or ByAci) is sent as null:
what COM's Color gives for one is not looked at yet (BI2). With `require_bylayer_color` asked, such an
object among the ones read sends the whole read to COM; without it, the colour is not read at all, so
the plug-in's answer stands. Also to COM: a box corner that is not finite, a row of the wrong shape,
an object that is not an entity (the plug-in refuses the read).
(4) **COM reads only what a rule needs.** The COM loop read colour and linetype of every object for
every check; it now reads them only when `require_bylayer_color` / `require_bylayer_linetype` is asked
(3 round trips per object instead of 5 for a layer-0 check). The answer is unchanged: `check` reads a
row's colour and linetype only for those two rules.
(5) **An older plug-in.** As D-127: `entity_properties` joins `bridge.NEWER_READS`; 1.8.0 and 1.8.1 say
they do not have it, and the check reads over COM; the capability manifest names no "faster from"
version for it until the release is named.
(6) **Layers and the reference stay COM's.** The 9 reads per layer and the reference drawing compare
are left: a drawing rarely has more than a few hundred layers, and `describe_layer` is shared with
other tools. Rejected: moving the rules into the plug-in (two copies of them to keep the same), and a
box for every object (`GeometricExtents` on 20,000 objects to use a handful).

---

## D-144 - Lengthen is its own tool; a fillet or chamfer takes a line, an arc or a polyline's end

**Decided:** 2026-11-23, by session S17 of the 2026-11-23 wave, building issue
[#154](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/154). **Status:** in force; tested offline only
(`tests/test_edit2d_geometry.py`, `tests/test_edit2d_tools.py`, `tests/test_live_check_lengthen.py`), live rows
BH1-BH11 NOT RUN. Adds to D-78, which stands: the same plain-Python geometry in `acad/edit2d.py`, written back
over COM by setting the object's own points, no plug-in change.
- **Lengthen is a new tool, `autocad_lengthen`**, not a mode of `autocad_trim_extend`. AutoCAD has LENGTHEN as
  its own command, a draftsman asks for it by that name, and trim and extend are "to a boundary" while this is
  "by a number". `mode` is `delta` (add, a negative value shortens), `total` (the whole object this long) or
  `percent` (100 changes nothing). One end changes: the one nearer `points`, else `end` (`end` or `start`).
  Level CHANGE, as `autocad_edit_vertex`. It keeps the object's handle, so it is not a replace job (no erase,
  no D-136 question). AutoCAD's LENGTHEN **DYnamic** and **Total angle** are not built: the first needs a
  mouse, the second is the same as Total for an arc.
- **How the end moves.** A straight end runs on along its own line, an arc end round its own circle and never
  to a full circle (refused, with the most it can grow). A shorter object is cut back along its own shape over
  as many segments as it takes, arcs kept as arcs. A closed polyline, a circle and a change that would leave
  nothing are refused; a locked layer and a sloping or tilted object as in D-78.
- **`autocad_fillet_chamfer` takes two objects of any mix of line, arc and open polyline.** Two lines still use
  the older two-line maths (their answers are unchanged). Anything else goes through one general rule: the
  two curves are met as if they ran on (a line for ever, an arc round its circle), as FILLET does with TRIM on;
  each keeps the part on one side of the corner and the other end is trimmed or extended to the tangent
  point. The fillet circle is the one tangent to both on the kept parts whose tangent points are nearest the
  corner; it is the short arc between them. When two curves meet twice, the corner is the one nearest the
  points to keep (`keep_points`, or a polyline's own body); without them it is the one that needs the least
  running on, and `note` says where the other one is.
- **A polyline gives its end segment.** The end of each open polyline that makes the nearer corner is used
  (its other vertices stay), and it stays one polyline, with the arc as a bulge only where the polyline
  already had one. The new fillet arc is a separate arc with the first object's look, as for two lines (D-78).
  Joining the two polylines into one, as AutoCAD may do, is not done here: join them afterwards with
  `autocad_join_curves`.
- **Chamfer to an arc is Heron's own rule.** AutoCAD's CHAMFER takes straight objects only (lines, polylines,
  rays, xlines; not checked in AutoCAD here), so a chamfer with an arc has no AutoCAD behaviour to copy. The
  distance is measured **along the curve** from the corner (round the arc), the chamfer line joins the two
  points, and the angle method is refused with an arc or a polyline. Two lines are unchanged.
- **Still not done:** a circle in a fillet (AutoCAD fillets a circle without trimming it), blend curves
  (not in #154), and a fillet between two curves that never meet even run on.

## D-143 - A plug-in job that touched nothing is aborted; the geographic location joins the transaction or is taken off; tiled viewports stay a View job

**Decided:** 2026-11-23, by session S15 of the 2026-11-23 wave, on issues
[#258](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/258) and
[#80](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/80) (the idea of Heron for Revit's D-160; no files
copied). **Status:** in force; tested offline only, live rows AQ15-AQ17 NOT RUN.

- **No empty undo step from the plug-in (#80).** Where the job's undo pieces are: the server opens the group
  (`StartUndoMark` / `EndUndoMark`, `core/registry.undo_mark`) and puts the `UNDO _Mark` down (D-18); the
  plug-in opens no group, but each of its operations ends in a transaction `Commit` (`PluginRunner`), the one
  piece the plug-in owns. Before, only a Read was aborted (D-34). Now every operation's transaction is watched
  (`TransactionWatch`: AutoCAD's own events for an object opened for change, appended, modified, erased,
  unappended or reappended, and a drawing or AutoCAD variable changed). One that touched none of those, and
  left no work for after it (a sheet to put on screen, a regen, a clean-up), is **aborted**: with nothing
  written, an abort leaves the same drawing a commit would, and it cannot leave an undo entry. Anything that
  could be a change keeps the commit, as before: aborting a real change would lose the job, an empty step
  costs one Ctrl+Z. The rule is `Bridge/OperationTransaction.cs`, tested offline.
- **Not done, and why (the server's group).** An empty `StartUndoMark` / `EndUndoMark` pair, or a lone mark
  with Ask to Keep on, may still leave an entry; whether AutoCAD keeps one is live row T7, unchanged. Taking it
  out afterwards needs one more `UNDO`, which would undo the modeller's own work if AutoCAD kept nothing
  ([05 §26](05-known-limits.md#26-a-job-that-changed-nothing-may-still-leave-an-undo-step)). Issue #80 closes with
  the plug-in's part; the server's part waits for T7 in issue
  [#263](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/263).
- **GeoLocation inside the transaction (#258 a): real only on the failure path.** `GeoLocationData.PostToDb()`
  then `tr.AddNewlyCreatedDBObject` is Autodesk's own documented order, and on success the location is in the
  transaction and in the server's undo group, so the set is one Ctrl+Z (that part of the issue is not real by
  the code; AQ15 checks it live). The real fault: when `AddNewlyCreatedDBObject` threw, the old code went on
  with the location **outside** the transaction, left open for write, kept on success and erased by hand only
  if a later check refused. Now `PostedObject.Post` either has it inside the transaction or takes it off at
  once (`EraseFromDb`) and refuses ("Nothing was changed" is then true). If taking it off fails too, the answer
  is a new `RunLeftBehind`: it says the location may still be there, and never "Nothing was changed". A post
  that itself fails added nothing; the unused object is freed and AutoCAD's own error answers.
- **Tiled viewports stay a View job (#258 b).** `autocad_tiled_viewports` deletes and adds viewport-table
  records, but the `*Active` records are AutoCAD's own record of the screen: ZOOM, PAN and
  `autocad_set_3d_view` write the same records, and those are View jobs too. The only other record is the named
  configuration "Heron", Heron's own name (D-111). A View job keeps its own undo step, and both Undos already
  count it as a step after the job (`views_since` in the gate, `ViewsSince` in the palette, D-54), so "undo the
  last change" never undoes the split by mistake; a test now holds that. As a Change job it would need the
  Changes padlock and a Keep question just to split the screen. No code changed for this; `core/risk.py` keeps it
  under VIEW, as AQ7 intends. AQ16 checks the split's own undo step live.

---

## D-142 - The dialog watch's live rows open their box with AutoLISP's alert, not with OPEN, CLOSE or PURGE

**Decided:** 2026-11-23, by session S21 of the 2026-11-23 wave, on the parent session's decision for issue
[#213](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/213). **Status:** in force; tested offline only
(`tests/test_live_check_heron.py`), live rows V1, V4, V6 and V7 NOT RUN. Settles how D-66's watch is tested;
it changes no rule of the watch.

**The gap.** Rows V1, V4, V6 and V7 of NEEDS-CHECKING group V typed `_OPEN`, `_CLOSE` and `_PURGE` through
`autocad_send_command`. All three are in `DIALOG_COMMANDS`, which Heron refuses before anything is sent, and
`suppress_dialogs` would have set FILEDIA to 0 anyway. So no live row could make AutoCAD open a box during
a Heron job.

**The way in.** `autocad_run_lisp('(alert "Heron live check")')` with Admin on. AutoLISP's alert is a real
modal box, opened in the middle of the job, and `autocad_run_lisp` is not refused for it. The watch's
rule is unchanged (Cancel, else No, else Esc; never OK, never Yes): the alert has only OK, so it gets Esc.
- **`DIALOG_COMMANDS` is not loosened.** OPEN, CLOSE and PURGE stay refused.
- **V1** the box is closed and named in `heron_dialogs`, and the next call works without pressing Esc.
  **V4** keeps its point (never Yes, the change stays, the drawing stays open) with a line drawn first; the
  "Save changes?" box itself cannot be reached. **V6** reads the add-in log for exactly one
  `dialog watch: '<title>' -> Esc` line and no error lines. **V7** reads the box's real title from V1's
  answer, then `expect_box=<title>, press="OK"` (`autocad_run_lisp` takes both, #101) must say "as this call
  asked", and a different title must still be closed by the watch. V7's Admin-off refusal is not measured by
  the runner: it never moves a padlock (D-59).
- **The title is read, never assumed.** What AutoCAD calls its alert box is not known from here.
- **The runner** (`tools/live_check_heron.py`) measures these four rows; `live_common.addin_log_lines()` is
  the one new helper (today's `addin-<UTC date>.log` in `%LOCALAPPDATA%\Heron\autocad\logs`). Each row has a
  good and a bad recording offline, and extra tests hold the watch to "never OK or Yes".
- **Not tested in AutoCAD.** If the live run shows the alert answered differently (a title that is empty, a
  Cancel instead of Esc), that is a finding for D-66, not for this entry.

---

## D-141 - A sheet tab is read from TILEMODE and CTAB; a layout's scale is SetCustomScale; a whole-sheet preview brings its close-ups

**Decided:** 2026-11-23, by session S16 of the 2026-11-23 wave, for issues
[#39](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/39),
[#40](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/40) and
[#41](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/41). **Status:** in force; extends D-90
(sheets) and D-125 (the tab on screen), and supersedes D-102's "the default preview stays one
picture" for a whole sheet only. Root-caused by reading the code; no AutoCAD here. Tested offline
only (`tests/test_sheet_tab_bugs.py`, `tests/test_preview_extents.py`); live rows D8, D20, D33 and
AM7 NOT RUN.

- **#40, found:** the COM page setup of a new sheet (`_set_page`, also `autocad_page_setup`) set
  `layout.CustomScale`. A layout has no such property; only a viewport has. Autodesk's ActiveX
  reference sets a layout's scale with `SetCustomScale(paper, drawing)`. pywin32 answers a property
  it cannot set with `Property 'Item.CustomScale' can not be set.`, which `errors.is_dispatch_failure`
  reads as a busy AutoCAD; once the layout was added that is "Outcome unknown: AutoCAD went busy",
  every call, also with `activate=false`, after the plotter and A1 were written: exactly row D8. The
  next line, `CenterPlot = True` on a layout plot, is refused by AutoCAD too (seen live in row D20).
  Now: `set_custom_scale` (tools/document.py) for the sheet and for the PDF export; centring is not
  asked of a layout plot (the answer says `centred: false` and why), and a refused centring is a note,
  not a stop. The plot style table, written after both, now gets there. The plug-in route (D-90) did
  neither and is unchanged. `is_dispatch_failure` is left as it is: it is shared by every tool, and a
  busy AutoCAD does give that same message.
- **#39, made robust (cause not certain):** the 2026-10-28 code read `doc.PaperSpace`, which threw
  on a sheet tab; D-90 already fell back to the layout's block. What is new: the space and the tab in
  `autocad_status` come from **TILEMODE and CTAB** first, AutoCAD's own variables, not COM's
  ActiveSpace / ActiveLayout, which lagged the tab on 2026-11-22 (D-125). A sheet tab is `"paper"`
  even with its viewport active, which is said as `viewport_active: true`. `get_space(doc, "paper")`
  and the paper count use the block of the sheet CTAB names whenever COM's ActiveLayout names another
  tab, or `doc.PaperSpace` throws. The window caption, version and drawing name are named in
  `unreadable` instead of failing. And the gate's first look at AutoCAD ran outside every tool's error
  handler, so a COM error there came out as a bare "Exception occurred": it is now an AutocadError,
  which status answers through and other tools refuse in words.
- **#41, made robust (cause not certain):** a picture of a whole sheet has too few pixels for its
  text (D-102's most likely cause); windows over its parts showed everything live. So with `detail`
  left out, an extents preview whose box is a **sheet** (A0-A2, ANSI D-E, ARCH D-E1, or its frame up
  to about 11 % smaller, at 1:1 or a common drawing scale up to 1:1000) and whose TEXTSIZE is smaller
  than the text the picture can read gets the four close-ups by itself, with `detail_added` saying
  why. `detail=1` keeps one picture. A drawing that is not a sheet, a sheet whose text reads, a
  window and the current view are unchanged, so most previews stay one picture. Not done: measuring
  the extents afresh. D-102 trusted a regen to refresh EXTMIN/EXTMAX, but Autodesk says they shrink
  only on ZOOM All / Extents; the plug-in's `entity_extents` cannot filter by space yet (its filter
  takes type, layer, block and colour only), so that is left (row AM4 says whether it matters).

---

## D-140 - A sequence with a replace step, and four more write-then-erase tools, get the whole-change question

**Decided:** 2026-11-23, by session S14 of the 2026-11-23 wave ("Yes, next 10"), on issue
[#255](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/255), found by S10 under D-136. Applies Ajmal's
D-136 choice ("Undo the whole change"); no new question to him. **Status:** in force; tested offline only
(`tests/test_gate.py`, `tests/test_sequence.py`, `tests/test_saved_and_release.py`), live rows NOT RUN
(NEEDS-CHECKING Group BG). Extends D-136, so D-50's erase question changes for these calls only.

**The gap.** D-136's gate knew a replace job by the tool's own name. `autocad_sequence` (and
`autocad_saved_command`, which runs one) calls each step's body directly inside one job named after the
sequence, so a join, explode, trim or break run as a step got no mark (Ask to Keep off) and D-50's
"Bring them back", which leaves both shapes on top of each other.

**The rule now.**
- **The gate is told the call's arguments.** `tool_errors` binds them with their defaults and passes them
  to `guarded(args=...)`. `gate.replacing(tool, args)` names the tool in the call that replaces objects,
  or None.
- **Steps.** A tool that runs others registers a step reader in `gate.STEPS_OF`: `sequence.steps_of`
  (the steps, checked by `plan_steps`, each with its tool's defaults) and `saved_commands.steps_of` (a
  `run`, the saved steps with the inputs filled). A sequence with any replace step is a replace job, as
  the tool alone is: the mark first with Ask to Keep on or off, **refused before any step runs** when no
  mark can be put down (the refusal names the step: "Run Several Tools In Order (its step Join ...)"),
  and the erase question "Keep the change, or undo the whole change?", whose undo goes back to the mark,
  so it takes back **the whole sequence**, the steps before the join too. Then the gate checks every
  step's new objects are gone. A sequence's or saved command's check-only `dry_run`, and a step list the
  tool will refuse anyway, are no replace job (nothing runs; the tool says what is wrong).
- **Four tools checked (the issue's list), from the code:**
  - `autocad_solid_boolean`: **added to `REPLACES`.** The first solid is changed in place to the union,
    the cut or the shared part, and the others are erased. Bringing back only the others leaves them
    inside a union, or in the hole they cut, and the first solid is not as it was.
  - `autocad_associative_array`: **added.** The array object holds copies of the sources, which AutoCAD
    takes in and erases; bringing them back leaves them on top of the array's first item.
  - `autocad_make_block`: **added when `keep_originals` is false** (its default, `gate.REPLACES_WHEN`).
    The objects are erased under the new insert; bringing them back doubles them. With
    `keep_originals=true` nothing is erased and nothing changes.
  - `autocad_add_region` (the outline tool, AP3): **added when `erase_outlines` is true**. Bringing back
    the outlines leaves them on the regions' edges. The regions' handles (`"regions"`) now count as new
    objects that undoing the whole change must take away (`gate._made`).
- **Unchanged:** every other tool and every sequence without a replace step, word for word (tested).
  The live-check runner still leaves AC1, AP3 and the AQ rows to an eye: the box now asks the
  whole-change question, which the runner cannot answer either.

---

## D-139 - A symbol-table name with a control character in it is refused before anything reaches COM

**Decided:** 2026-11-23, by session S13 of the 2026-11-23 wave ("Yes, next 10"), on issue
[#249](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/249), found by S7 under D-133. **Status:** in
force; tested offline only, live rows NOT RUN (NEEDS-CHECKING Group BF).

`validate_name` (acad/tables.py) refused `< > / \ " : ; ? * | , = and the backtick, and stripped the ends, but a line break,
tab, Esc, NUL, DEL or other control character inside a name passed. It now calls the shared
`refuse_control(name, "<kind> name")` from `acad/lisp.py` (D-133, not copied) **first, on the raw name**:
`strip()` would drop a trailing newline or tab unseen. The refusal is the D-133 sentence ("The layer name
holds a line break, which cannot be typed into AutoCAD's command line ... Nothing was typed.").

**Callers read (every `validate_name` call site, plus `ensure_layer` and `ensure_linetype`, which validate
inside):** all go through `validate_name`, so all are now covered. None types the name at the command line
or quotes it into LISP: layers, convert (unmatched_layer, off_layer_0), draw_extra, materials, pdf_import,
settings (text, dimension and other styles), sheets (layout; its only SendCommand is MVIEW with numbers),
superhatch (block holder), views (camera view; the save-view typing site already had its own check),
xrefs. No caller needed a change. One note outside these callers: `autocad_super_hatch`'s `layer` is
passed to the plug-in without `validate_name`; it is not typed or LISP-quoted, so it is left for the parent
to decide.

---

## D-138 - Block attributes are read by the plug-in in one go; the writes stay COM's, each block looked up by handle

**Decided:** 2026-11-23, by session S12 of the 2026-11-23 wave ("Yes, next 10"), on issue #198 (rank 7
of #74), under D-114. **Status:** in force; tested offline only, live rows NOT RUN (NEEDS-CHECKING
Group BE). `autocad_extract_attributes`, `autocad_export_attribute_sheet` and the reads of
`autocad_set_attributes` and `autocad_apply_attribute_sheet` ask the plug-in's new Read operation
`block_attributes`; COM stays the fallback, as D-114 sets out. The rules:
(1) **Raw facts, one loop.** The plug-in selects with COM's INSERT filter (and the layer) and sends
every block reference in the order selected, none left out: handle, `Name` (the `*U` name, as COM's
Name), real name (the dynamic block's own name, as COM's EffectiveName; D-127's `RealName`), layer,
insertion point (`Position`), the layout its owner is (`Layout.LayoutName`, null when the owner is not
a layout or cannot be read, as `_layout_of` gives over COM), whether its block definition holds
attribute definitions, and its attributes in the reference's own order with tag, text and the
invisible, constant and multiline flags. The server turns each row into a stand-in with COM's property
names (`text_tools.PluginBlock`), and one loop (`text_tools.attribute_blocks`) reads COM objects and
stand-ins alike: the `HasAttributes` skip, "EffectiveName or Name", the block name matched without
case, the `{tag: value}` dict (a tag twice keeps its first place and its last value). The block name
is never sent: it is matched by the same Python either way.
(2) **The writes stay COM's** (moving them is #200). After a plug-in read, `_attribute_refs` hands
the writing tools a `ComRefs` map in place of the COM objects it read: each changed block is looked
up by its handle (`resolve_handle`) only when a change needs it, so a dry run looks nothing up.
`objects.get(handle)` gives None for a block erased since the read, and `autocad_apply_attribute_sheet`
lists that cell as failed, as before. A Read operation inside a Change or Publish job is allowed by
the bridge (a job's level covers every level under it; a Bridge test runs it in all three jobs), and
the plug-in aborts a read's transaction, so it should leave no undo step (BE9 checks that live).
(3) **Read over COM when not sure.** As D-134, a multiline or constant attribute is not trusted yet;
new here, nor is a reference whose attributes and definition disagree: none on it while the
definition defines some (a block of constant attribute definitions only), or some on it while the
definition defines none (attribute definitions deleted after the insert). COM's `HasAttributes` may
follow either, which no one has looked at (BE7). Either sends the whole read to COM, but only when the
tool would read that reference: with `block_name`, a reference of another block is skipped by the loop
before anything about its attributes is read, so it cannot differ, and the plug-in's answer stands.
Also to COM: a real name the plug-in could not read, attributes it could not all read, a number that
is not finite, or a row of the wrong shape. The invisible flag is carried (COM's `Invisible` on the
stand-in) and filters nothing, as over COM.
(4) **An older plug-in.** As D-127: `block_attributes` joins `bridge.NEWER_READS`; 1.8.0 and 1.8.1
(and a plug-in built before this) say they do not have it, and the tools read over COM; the
capability manifest names no "faster from" version for the four tools until the release is named.
Rejected: extending `entity_texts` (#197) instead of a new operation. It lacks the real name, the
layout, the invisible flag and the definition's attribute definitions; adding them under an option
would give one operation two row shapes, with S8's tests and parser pinned to the first. The shared
C# pieces are reused instead: `EntityReads.TryAttributes` (which `entity_texts` now calls too, its
answer unchanged), `TextAttribute` (with `Invisible`, which `entity_texts` does not write) and
`BlockReads.RealName`.

## D-137 - The runner's seven suspected tool bugs, each settled: four fixed, three not bugs; a table record made and erased in one job is no erase

**Decided:** 2026-11-23, by session S11 of the 2026-11-23 wave ("Yes, next 10"), on issues
[#218](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/218) (found by reading the code while the
live-check runner was written) and [#254](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/254), and
S13's follow-up in D-139. **Status:** in force; tested offline only (each fix has a test that failed
before it), live rows NOT RUN (NEEDS-CHECKING Group BD). Refines D-50's count; D-83 and D-102 stand.

**Fixed:**
1. **A table record made and erased in one job is no erase** (the super hatch xref). `ChangeWatch` counts
   only drawn objects as added, but any table record as erased. So a super hatch refused after it had
   attached its xref (it detaches it again, `SuperHatch.Tile.Fail`) reported the xref's block record, and
   any layers the xref brought, as erased, and the gate raised the keep-erased box for a job that failed;
   "bring them back" would have un-erased a detached xref. Now `ChangeWatch` tells `JobChanges` of a table
   record appended in the job (`RecordMade`); it is still not counted as added, but its erase in the same
   job is "never made", as D-50 already said of a scratch object. A record made in an **earlier** job, or
   one that was there before (a merge, a purge), is an erase exactly as before. The rule is in the Bridge
   and tested; whether AutoCAD sends `ObjectAppended` for `AttachXref`'s record is BD1.
4. **Preview close-ups of a window out of plan are skipped**, as D-102 said they are: `_plot_png` checked
   the plan view only for `area='extents'`. A model-space window with `detail` 2 or 3 in a 3D view, a
   turned UCS or a twisted view now gives the one picture and `detail_skipped` with the reason. A paper
   layout's window is always flat and still splits.
6. **A CSV's separator is read, not assumed.** `autocad_table_from_excel` read a semicolon CSV (a European
   Excel) as one column. One helper, `acad/attribute_sheet.csv_delimiter`, now serves it and the attribute
   sheet: comma, semicolon or tab, whichever the first line holding any has most of, outside quotes. The
   attribute sheet used to count over the first 4 KB, where decimal commas below a semicolon header could
   outvote it ("1,5;2,5"); Excel pads every row, a title too, with the same separators, so one line is
   enough. A tie is a comma. Not changed: `layer_standard._delimiter` (it reads the header line already)
   and `text_tools._read_rows` (`autocad_set_attributes(csv_path=...)`, comma only), issue
   [#259](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/259).
7. **`autocad_copy_from_drawing` no longer copies by handle unseen.** A handle is unique only inside one
   drawing, and low handles overlap in nearly every pair of drawings, so a handle read in the active
   drawing cannot be told from one read in the source: it is **not** refused or warned on by guessing.
   Instead (a) a handle that names no drawn object in the source (a layer, a style, a block definition:
   no `Layer` of its own) is refused before anything is copied, and (b) the answer and the dry run name each
   source object's type and layer (`source_objects`, the first 50, `source_objects_left_out` for the rest),
   so the chat can see a wrong object before or after the copy. A wrong handle that names a drawn object
   in the source is still copied: this makes it visible, it does not detect it.
- **S13's follow-up (D-139):** `autocad_super_hatch` validates `layer` with `validate_name` before anything
  is sent, and sends the trimmed name.

**Not bugs, with the reason (said on #218 too):**
2. **`autocad_dimension_run(dim_style=...)` deleting a dimension that will not take the style** raises no
   box: the dimension was appended in the same job, so its erase is "made and erased in the same job"
   (`JobChanges.Erased`, test `A_scratch_object_made_and_erased_in_the_job_is_neither`). The only record
   that could still have counted, its anonymous `*D` block, is covered by fix 1.
3. **`autocad_update_table_links`' answer** was put right on 2026-11-22 (#191): the docstring now lists
   `updated: [{handle, source}]` and `not_linked`, which is what `ExcelTables.Update` writes. One unreadable
   workbook refusing the whole update is D-83's rule (one transaction, nothing half-updated), and the
   docstring says so.
5. **`draw_extra._flat_z` reading a line's ends, not its normal**, is right. A line is its two ends: equal
   Z means level in world plan, whatever UCS drew it; its normal only sets the direction of a thickness.
   Points and blocks are placed at world points along it. A line drawn up a tilted UCS's Y axis climbs and
   is refused (AP10 tries that one). A pinning test marks a level line with a tilted normal.

**#254, gate state between tests.** `gate._no_mark` (why the last `_mark()` put no mark down, for a
Discard's words, #206) is set by the real `_mark()`; `test_answers` and `test_busy_refusals` call it, and
the `env` fixture's fake `_mark` never clears it, so a later Discard said "AutoCAD was in a command". The
fix is in the gate: `gate.reset()` (the fresh start the fixture and a server start use) forgets it too,
and the test that set it puts it back.

**Register rows reworded (#218):** AB5 (a restore lists on / frozen / locked only), AB7 and AC3 (the merge
and the sync raise the erase box first), AH6 (looking -X the bend and riser are behind the plane; give
the duct's `handles`), AH7 (3200 cuts the bend up, 600 x 565.7; the level legs' top face is AutoCAD's
call; `handles`), AE2 (perspective may stay off after a switch from 2D Wireframe; the runner now restores
the view by hand when PERSPECTIVE reads 0). The two AQ items added to #218 later (`GeoLocation.Change`,
`autocad_tiled_viewports`) were not among the seven and moved to their own issue,
[#258](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/258).

## D-136 - A replace edit's erase question undoes the whole change; xref layers are never made current

**Decided:** 2026-11-23, the erase question by Ajmal PS, the rest by session S10 of the 2026-11-23 wave
("Yes, next 10"). **Status:** in force; tested offline only (Python tests in `tests/test_gate.py`,
`tests/test_layer_states.py`, `tests/test_edit2d_tools.py`, `tests/test_offline.py`; bridge tests in
`EraseWordsTests.cs`, `JobChangesTests.cs`, `BridgeTests.cs`, `PaletteTests.cs`), live rows NOT RUN
(NEEDS-CHECKING Group BC). Issues [#208](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/208) and
[#212](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/212), and the follow-up S6 found in D-132.
Amends D-50's erase question for four tools only, and refines D-130.

**The fault (#208).** Four tools replace objects: they write the new shape, then erase the old one.
`autocad_join_curves` (the kept piece already holds the joined shape), `autocad_explode` (the pieces are
made, then the original goes), and `autocad_trim_extend` / `autocad_break_curve` on a circle (a new arc,
then the circle goes). D-50's default, "Bring them back ... the rest of the job stays", brought back only
the erased object, so Enter left the old and the new shape on top of each other: B on a longer A, the
block under its own pieces, the circle under its arc.

**Ajmal's choice.** Asked on 2026-11-23, he chose **"Undo the whole change (Recommended)"**, put to him as:
*"The box asks 'Keep the change, or undo the whole change?'. Enter or Esc puts the drawing back exactly
as it was before the tool ran, like Ctrl+Z on a whole Join Geometry in Revit. Nothing is ever left
doubled."*

**The rule now, for those four tools (`gate.REPLACES`):**
- **The mark always.** The gate puts its UNDO mark down before the job whether Ask to Keep is on or off
  (before, only with Ask to Keep on). The plug-in is told at `end` that the job is marked (D-130), so
  the palette's Undo and `autocad_undo_last` also go back to that mark after a Keep.
- **No mark, no job.** When the mark cannot be put down (UNDO off or one step, AutoCAD in a command,
  UNDOCTL unreadable), the tool is **refused before anything is sent**, with the reason and the fix
  ("Turn UNDO on (UNDO > All)"). Undoing the whole change needs the mark, and bringing back only the
  erased objects is exactly the doubling. This refuses a trim or break of a plain line too in a drawing
  with UNDO off, and a replace job with the erase question switched off; it is rare and says why.
  **Confirmed by the owner, Ajmal PS, on 2026-11-23 ("Yes, keep it").**
- **The question.** The server sends `ask_erase` with `"whole": true` only for these tools and only with
  the mark down; every other request is byte for byte as before. The box (`EraseWords`, in the bridge,
  tested) reads "Keep the change, or undo the whole change?", the first and default choice "Undo the
  whole change", the second "Keep the change". It brings nothing back itself and answers `undo_whole`
  for anything but a clear keep, including a box it could not show in time (no restore is queued, which
  could double the shapes after a failed undo).
- **Every non-keep answer undoes the whole job** back to its mark with UNDO Back, the same path as
  Discard, the palette's Undo and `autocad_undo_last`: `undo_whole`, `restored` (a plug-in older than
  this, which ignores `whole` and brings the objects back; UNDO Back goes past its restore, D-130), and
  `unknown` (the plug-in could not be heard: only a clear keep keeps, and back at the mark nothing is
  lost). Then the gate checks that what the job made (`created`, `new_handles`, `replaced_by`) is gone
  and what it erased is back; if not, or if UNDO Back fails, OUTCOME UNKNOWN with the handles.
- **What the chat is told.** "NOTHING CHANGED - the modeller did not choose Keep the change, so Heron
  undid the whole change: the drawing is back exactly as it was before the job.", and the body says
  "Undone: ... Nothing was kept." The job ends `discarded`, so the palette card shows discarded with no
  buttons, and `autocad_undo_last` has nothing to undo. A tool that had failed part-way keeps its own
  error, with the undo said after it.
- **Keep the change** keeps all of it (DONE, "the modeller chose Keep the change"). With the erase
  question off in Settings (D-123) nothing is asked and the change stays, said as before. With Ask to
  Keep on, Keep or Discard covers it as before; a dry run is only rolled back, as before.
- **A side effect, kept on purpose.** A replace job that puts its mark down and writes nothing (a
  refused trim) now clears the chat's last change, by D-130's #209.2 rule: its mark is the newest, so
  UNDO Back for the older job would stop at it.
- **Unchanged:** every other tool's erase question, word for word (tested), its default and its restore.
- **Not covered yet ([#255](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/255)).** The gate knows
  the tool by its own name, so a join, explode, trim or break run as a step of `autocad_sequence` (or a
  saved command) still gets the usual question. Other tools with the same write-then-erase shape
  (a solid boolean, a block made in place, an associative array) are to be checked one by one there.

**#212, the other follow-ups of PRs #151 and #153.**
1. **Isolating an xref layer.** `isolate_plan` picks the first kept layer **of this drawing's own** (no
   `|`) to make current. With only xref layers kept, `others='off'` leaves the current layer as it is
   (turned off with the rest; AutoCAD allows that), and `others='freeze'` is refused before
   `HERON-ISOLATE` is saved or anything changes, since AutoCAD will neither make an xref's layer current
   nor freeze the current layer.
2. `autocad_trim_extend`, `autocad_break_curve` and `autocad_join_curves` are flagged destructive, as
   `autocad_explode` was; all four are in `test_destructive_tools_are_flagged`.
3. `edit2d._width`: PR #205 had put `raise_if_busy` in; it now lets **any** retryable error up
   (`is_retryable`: a dispatch failure or RPC_E_SERVERFAULT too), so a stuck AutoCAD is never "width
   changes along it". A real failure of the width read still is.
4. `autocad_layer_states`: "which layer states does this drawing have?" is a "Don't use when", naming
   autocad_list_layers.

**The Keep question's zoom (refines D-130).** D-130 counted the Keep question's select-and-zoom as an
undo step after the job whenever a drawing was open. With nothing selectable, or a zoom that did not run,
there is no such step, and the palette's Undo and `autocad_undo_last` refused, blaming a zoom that never
happened. Now `AskKeep` counts it (`ActivityLog.ShownForKeep(job, zoomed)`) only when
`ShowOutcome.Zoomed` is true, a throw inside the select-and-zoom counting as zoomed (it cannot tell), and
the `ask_keep` answer carries `"zoomed"` so the gate's own `views_since` follows the same word. A plug-in
that does not say is taken as having zoomed, the safe side. No protocol version bump: both new fields are
optional.

---

## D-134 - Lengths and texts are read by the plug-in in one go, dressed as the COM objects they stand for

**Decided:** 2026-11-23, by session S8 of the 2026-11-23 wave ("Yes, next 10"), on issues #195 and
#197 (ranks 4 and 6 of #74), under D-114. **Status:** in force; tested offline only, live rows NOT RUN
(NEEDS-CHECKING Group BB). `autocad_total_length` and `autocad_measure(layer=...)` ask the plug-in's
new Read operation `entity_lengths`; `autocad_count_text` and `autocad_find_text` ask `entity_texts`.
COM stays the fallback, as D-114 sets out. The rules:
(1) **Raw facts, and the tools' own COM code reads them.** The plug-in sends, per selected object in
the order selected, what it read off the .NET object: for `entity_lengths` the class (COM's
ObjectName), layer, length (`Line.Length`, `Polyline.Length`, `Polyline2d.Length`,
`Polyline3d.Length`, `Arc.Length`, `Circle.Circumference`), area (`Curve.Area`, `Hatch.Area`,
`Region.Area`), closed flag and, for a spline or an ellipse, its definition (NURBS data; radii and
parameters); for `entity_texts`, one group per filter asked for (text, mtext, block references), each
object's handle, layer, text (a text's `TextString`, an mtext's `Contents`, formatting codes left in),
insertion point (`Position` / `Location`), block `Name` (the `*U` name, as COM's Name) and attributes
in the reference's own order. The server turns each row into a stand-in object with COM's property
names (`takeoff.PluginEntity`, `text_tools.PluginText`), and the loops that read COM objects read
these unchanged: `curve_length`, `_area`, `autocad_measure`'s loop, `count_text`'s and `find_text`'s.
So a spline or an ellipse is measured by `geometry.nurbs_length` / `ellipse_length` from the same
numbers either way, and nothing about the answer is built twice.
(2) **Only what COM gives.** .NET gives more than COM: an ellipse is `Closed`, a 3D polyline and a line
have an `Area`, a helix is a `Spline` (the plug-in sends no definition for it, and the server would not use one). A stand-in has only the properties COM has for its class, from `takeoff.COM_FACTS`,
read off AutoCAD's own type libraries (`axdb24enu.tlb`, `axdb25enu.tlb`, `axdb26enu.tlb` list the
same: a 3D polyline has Length and Closed but no Area; an arc ArcLength and Area; a circle
Circumference and Area, no Length; an ellipse Area only; a spline Area and Closed). Reading any other
raises AttributeError, as COM does, so a full ellipse still has no area in `total_length` and a circle
still adds no length in `measure`. `tests/test_plugin_length_text_reads.py` checks the table against
those type libraries when AutoCAD is installed (skipped in CI).
(3) **Read over COM when not sure.** The whole read goes to COM when an object's class is not in the
table (in `measure`, which reads every class; `total_length` asks for the curve classes only), a
number is not finite (the plug-in writes the text "not finite", since its JSON writer refuses NaN), an
attribute is multiline or constant (not yet shown to read the same, BB rows), a group is missing for a
filter asked for, or anything has the wrong shape. These checks come before the loops, whose broad
`except` would otherwise turn a bad row into a quietly different answer.
(4) **An older plug-in.** As D-127: `entity_lengths` and `entity_texts` join `bridge.NEWER_READS`;
1.8.0 and 1.8.1 say they do not have them and the tools read over COM; the capability manifest names
no "faster from" version for these four tools until the release is named.
`_attribute_refs` (`text_tools.py`) is unchanged: `count_text` has its own loop, and the block-attribute
reads move in #198. Rejected: matching the search text in the plug-in (C#'s lower case is not
Python's `.lower()` for every letter, so a match could be missed); measuring splines and ellipses in
the plug-in (the server's own sum would differ in the last digits); a merged "length" fact (the two
tools read different properties: `total_length` takes Circumference, `measure` does not).
## D-133 - Text typed with SendCommand refuses control characters; run_lisp asks for a named box once per job; a stopped job gets no expect_dialog

**Decided:** 2026-11-23, by session S7 of the 2026-11-23 wave ("Yes, next 10"). **Status:** in force; tested offline only, live rows NOT RUN (NEEDS-CHECKING Group BA). Issues [#242](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/242) and [#210](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/210).

**Typed text (#242).** D-129 escapes control characters in text that goes into an AutoLISP string, but a
few tools type text straight at the command line. Each path was read, not assumed:
- `tools/views.py` `-VIEW _Save {clean}`: **a real hole.** `validate_name` strips the ends and refuses
  `< > / \ " : ; ? * | , = ``, but lets a newline, an Esc or a tab inside the name through, and the view name
  is typed. Fixed: `refuse_control(name, "view name")` before the name is cleaned (a trailing newline would
  be stripped unseen), and again at the typing site `_save_screen`, before the old view is deleted.
- `tools/drafting.py` (`wipeout_command`) and `tools/dimensions_edit.py` (`dimbreak_command`): **safe.**
  Only `float()` numbers and handles that match `[0-9A-Fa-f]{1,16}` are typed; the rest is fixed words.
  A boundary handle is looked up through COM, never typed. Tests prove it.
- `tools/coordinates.py` `_send`: **safe.** The only lines are `_.UCS _World` and `_.UCS _View`, reached
  only for two values of a closed `Literal`. A test runs the tool with hostile modes.
- `tools/sheets.py` `mview_command`: **safe.** Four numbers, `:.4f`.
- `tools/solids.py` `_.VSCURRENT {option}`: **safe.** The option comes from `VISUAL_STYLE_OPTIONS` by a
  key checked against `VISUAL_STYLES`; a name that is not on the list is refused before AutoCAD is touched.
One helper, not a copy: `acad/lisp.py` `refuse_control(text, what)` raises `AutocadError` for a control
character and uses the very `is_control` and `_refused_character` that `escape_control` uses, so "control"
means the same on both sides: below 0x20, DEL, NUL, U+0080 to U+009F, U+2028, U+2029, a lone surrogate.
Nothing can be escaped on a command line, so it is refused in plain words ("holds a line break ... Nothing
was typed."); accents, Arabic, Malayalam and the rest of Unicode pass. *Not done, noted for later:*
`validate_name` itself (26 callers, `acad/tables.py`, outside this session's area) still lets control
characters into layer, style and block names; those names go to COM, not to the command line
([#249](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/249)).
Also read, not changed: `autocad_purge` and `autocad_audit` type fixed words picked by a checked option.

**run_lisp named box on a busy retry (#210, part 1).** `autocad_run_lisp` asked the plug-in for its one
named button inside `work()`, and `work()` runs again on a busy retry in the same job, so the second ask was
refused ("once per job") when AutoCAD was only busy. Chosen over moving the ask below the reads: `work()`
now keeps a flag and asks once (a closure variable lives across the retries of one call, as the job does).
Moving it would have put the plug-in's refusal after the writes of USERS1, USERS2 and OSMODE; letting
`DialogWatch.Expect` take the same pair twice is plug-in code outside this session's area. A real refusal
of the first ask still stops the call with nothing sent. `autocad_send_command` has no retryable step after
its ask, so it was left alone.

**HERONSTOP and `expect_dialog` (#210, part 2).** `BridgeProtocol` refused begin, send_quiet and run for a
stopped job but still took `expect_dialog`, so a stopped job could arm the dialog watch. It is refused now,
with the same "Stopped" answer (this adds `expect_dialog` to the list in D-51, which stays as written). A bridge test begins an Admin job, names a button (taken), stops Heron,
names another (refused, `refusedBy` Stopped, nothing reached the host).

---

## D-132 - Select, Zoom, show and the Keep question select only drawing objects in the space in front

**Decided:** 2026-11-23, by session S6 of the 2026-11-23 wave ("Yes, next 10"). **Status:** in force;
tested offline only (bridge tests), live rows NOT RUN (NEEDS-CHECKING Group AZ, and X25 re-opened).
Issue [#234](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/234), the live FAIL of X25 in 1.8.0.

**The fault.** `Showing.SelectAndZoom` passed the id of every handle a job made or changed that still
existed to `Editor.SetImpliedSelection`. The palette's handles are entities only (`ChangeWatch` counts an
appended or modified `Entity`, nothing else), but not all of them are in the space in front. A multileader
style with an arrow other than closed filled makes AutoCAD add the arrow's block definition
(`DrawingStyles.Arrow` sets DIMBLK), and its lines and solids are entities **inside a block definition**.
Those, attributes, and objects on another layout cannot be selected: AutoCAD throws `eInvalidInput`, the
whole click did nothing, and the zoom after it never ran. This is the likely cause of X25 (its jobs made
multileader styles), read from the code and the log, not proven in AutoCAD. `autocad_show` takes any
handle the chat gives, so there a style or a layer can come in too.

**The rule now.** Each handle is looked up and given a place (`ShowPlace`, in the bridge):
- **in the space in front**: an `Entity` whose owner is `Database.CurrentSpaceId`. Only these are selected,
  and the zoom frames only these. An attribute or an old-style polyline vertex selects the object it
  belongs to (the owner chain is followed up to four steps), each id once.
- **other space**: owned by a layout's block table record (`IsLayout`) that is not the one in front.
- **inside a block**: owned by a block definition, or by an object that is not in this space.
- **not a drawing object**: not an `Entity` (a style, a layer, a definition).
- **gone**: erased, not in the drawing, or not a handle.

`ShowPick` (bridge, tested offline) sorts them and words the palette's line through `PaletteTexts.Shown`:
"Selected 2 objects. 3 could not be selected: 1 is on another layout or the Model tab and 2 are not
drawing objects (a style, a layer or a definition)." With none selectable: "Nothing of this job can be
selected here: ..." (and "Switch to the tab they are on" when some are on another tab). All gone keeps
the old sentence.

**Never throws, never says more than is true.** `SetImpliedSelection` itself is now in a catch: if AutoCAD
still refuses (a cause not foreseen here), it is logged, the zoom still runs, and the line says AutoCAD
would not select them. The count every caller gets (`ShowOutcome.Count`) is what is really selected:
- **the palette** says that number;
- **`autocad_show`** answers `shown` as that number, keeps `not_found` for the gone ones, adds
  `not_selectable` (each handle with `other_space`, `inside_block` or `not_a_drawing_object`) and
  `selection_refused`, and sends `ISOLATEOBJECTS` only when something is really selected (with no
  pickfirst set it would stop at "Select objects" and leave a command open);
- **the Keep question** says "N objects ... are selected and in view" only for what is. Before, a throw
  inside its main-thread work ended that work, `TryInvoke` returned false and `AskKeep` answered
  "discard": with Ask to Keep on, a job that made a style could be discarded without the box ever
  showing (read from the code, not seen live). The select is now also in its own catch there.
- More than 500 handles: nothing is selected and the line says so, instead of claiming 500+ selected.

**Not changed.** D-124's buttons still show Select and Zoom whenever the job has handles to show: the
bridge cannot tell where an entity is offline, so a job whose only objects are inside a block definition
(a multileader style's arrow block) gets the buttons, and the press says why nothing can be selected.

---

## D-128 - Every busy refusal in the block, table, light and copy tools is proven per tool; `save_view(replace=true)` never deletes a layout's view

**Decided:** 2026-11-23, by session S2 of the 2026-11-23 wave ("Yes, next 10"). **Status:** in force; tested offline only, live rows NOT RUN (NEEDS-CHECKING Group AV). Issues [#189](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/189) and [#190](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/190).

**Busy refusals (#189).** The issue listed `except` blocks in `blocks.py`, `tables.py`, `lighting.py` and
`between_drawings.py` that took AutoCAD's busy refusal for "skip that insert", "this cell was not set",
"this AutoCAD has no EXPVALUE", "no block called X" and "nothing with that handle". Reading the code on
2026-11-23 found D-100 (#36, PR #205) had already put `raise_if_busy(exc)` first in every one of them,
and `tests/test_busy_sweep.py` already fails when one is missing. What was still missing was the proof
per tool, which the issue asked for. So no source change was needed there; `tests/test_busy_block_table_light_copy.py`
runs each tool listed with a stand-in drawing that refuses, through the real retry loop
(`connection._with_retry`):
- `autocad_sync_attributes`: 4 inserts, 2 busy (the issue's stand-in) -> "AutoCAD stayed busy", the plug-in is sent nothing; the same for a nested insert, a holder block, a layer lock read and the block look-up ("no block called" is said only when it is really missing).
- `autocad_table_from_excel` (`fill_table`): a busy cell, title, column width or text height -> OUTCOME UNKNOWN, never `not_set` with the table called done. `autocad_set_table_cells`: a busy cell -> OUTCOME UNKNOWN, never listed as refused.
- `autocad_set_render_exposure` and `autocad_list_lights`: a busy read is "stayed busy", not "This AutoCAD did not answer for EXPVALUE ... Nothing was changed" or a null exposure; a busy read-back or write is OUTCOME UNKNOWN.
- `autocad_copy_from_drawing`: a busy handle, owner, block definition or copy is "stayed busy" / OUTCOME UNKNOWN, never "has nothing with the handle(s)" or a shorter list.
Each class has a control: an error that is NOT busy ("Key not found") keeps the old, harmless fallback.
With `raise_if_busy` made a no-op in the four modules, 18 of the 25 tests fail (the other 7 are the controls).

**`save_view` (#190).** The docstring said a layout's view of that name is refused even with
`replace=true`; the code deleted it (`existing.Delete()`, both the window path and `from_screen`). Now
`_refuse_a_layouts_view` runs before the undo mark: a view is the Model tab's only when its `LayoutId`
equals the Model layout's `ObjectID` (or `ObjectID32`), the same test `RenderView.cs` makes for the
camera view. Otherwise it is refused in plain words and nothing is deleted: "'DETAIL-A' is a view of a
layout (a sheet), not of the model, so replace=true does not replace it and nothing was changed. Give
the new view another name."
- **Three cases.** The view is deleted only when its `LayoutId` equals the Model layout's `ObjectID` (or `ObjectID32`). A different, real id is "a view of a layout (a sheet)". A `LayoutId` of 0, missing or unreadable says "AutoCAD did not say which tab the view belongs to": nothing proves it is a model view, so it is not deleted. A busy refusal on those reads goes up as it is (D-100).
- **What is known and what is not.** The type library of this install (`acax26enu.tlb`, read offline on 2026-11-23) has `IAcadView.LayoutId` and `IAcadLayout.ObjectID`, so the members exist. NOT known: what a Model-tab view reports (the Model layout's id, or 0). The issue's pointer to `RenderView.cs` is loose: that file tests `IsPaperspaceView`, not a layout id. If a model view reports 0, `replace=true` is refused for every view: the failure is a refusal, never a deletion. Live rows AV5-AV7 decide it; if AV6 is refused, the follow-up is a plug-in read of the view's paper-space flag (as `RenderView.cs` reads it), not deleting on a guess.
- Without `replace`, the old "already has a view called" refusal is unchanged.

## D-130 - The palette's Undo takes the server's word on the UNDO mark; the gate's answers follow what the drawing holds

**Decided:** 2026-11-23, by session S4 of the 2026-11-23 wave ("Yes, next 10"). **Status:** in force;
tested offline only (bridge tests in `PaletteTests.cs` and `BridgeTests.cs`; Python tests in
`tests/test_gate.py`, `tests/test_busy_refusals.py`, `tests/test_memory_and_checks.py`,
`tests/test_why_and_gaps.py`), live rows NOT RUN (NEEDS-CHECKING Group AX). Issues
[#206](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/206),
[#209](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/209) and
[#244](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/244). Refines D-54, D-68 and D-124; they
are not rewritten.

- **The mark is the server's word (#206).** `end` carries `marked`: true only when the gate really
  put its UNDO mark down before the job. `ActivityLog` sets `Marked` from it at `end`, and only for a
  Change job that is not itself an undo. It no longer works it out from Ask to Keep at `begin`.
  Ask to Keep on is not enough: the gate puts no mark down when AutoCAD is in a command
  (`CMDACTIVE`), when UNDO is off or keeps one step, or when UNDOCTL cannot be read. `UNDO Back` with
  no mark of the job's own goes back to an earlier mark, and the earlier Heron job and the modeller's
  work go with it. A missing `marked` (an older server) or anything but a JSON `true` is no mark, so
  the palette's Undo is `UNDO 1`. D-68's rule otherwise stands: with no mark, a Heron zoom or show
  since refuses.
- **The Keep question's zoom counts as a zoom since.** A job can now be asked Keep or Discard with no
  mark (AutoCAD was in a command). Before, "asked" always meant Back, which took the question's own
  select-and-zoom with it. That zoom (`Showing.SelectAndZoom`, COM `ZoomWindow`, undo recording on) is
  an undo step after the job. So with no mark, `ActivityLog.ShownForKeep` counts it as a view since,
  and the gate keeps `views_since` 1 for `autocad_undo_last`. Both then refuse one step, as for any
  Heron zoom since.
- **A busy AutoCAD is never "no mark".** `_mark()` lets every retryable error up
  (`errors.is_retryable`, wider than the busy refusal it let up before). The retry loop asks again,
  and an AutoCAD still busy ends the call before anything is sent (D-100). Why there is no mark is
  kept, so a Discard that cannot run says the real reason (in a command, UNDOCTL not readable, UNDO
  off) instead of always "UNDO is off (UNDOCTL)".
- **After the erase question brought objects back (#209.1).** `_ask_erase` returns its answer. The
  objects brought back are taken off the count: `heron_changes`, the activity list and the plain line
  count only what is still erased. A Change job with everything back and nothing else counted is
  NOTHING CHANGED, with a sentence saying so. An Admin job (a raw command) stays DONE with the
  "not counted" wording, because a command can change settings that are not counted. This departs from
  the issue's "NOTHING CHANGED" for that one case. In every other case the line ends with what came
  back: all, some ("1 of the 4"), the plug-in's own message when it could only queue the restore (then
  no count changes, because nothing is back yet), or "none came back: look at the drawing".
- **No one-step undo after a restore (#209.1, #244).** The plug-in brings objects back in its own
  transaction after the job, so the last undo step is the restore. `autocad_undo_last` is given
  nothing to undo after any restore. The palette refuses and hides an unmarked Undo for that job
  (`ActivityLog.BroughtBack`, told by the add-in's `AskErase`). With a real mark, `UNDO Back` goes past
  the restore to the mark and is still offered.
- **An empty mark ends the chat's undo (#209.2).** A Change job that put a mark down and wrote nothing
  leaves `_last_change` empty. Its mark is now the newest, so `UNDO Back` for the older job would stop
  there, undo nothing, and with no new handles to check say "undone".
- **`gaps` advice (#209.3).** `outcome_unknown` and `discard_failed` are matched before
  `autocad_busy`. Their messages often say AutoCAD was busy, and "Press Esc, then try again" is the one
  thing not to do after them.
- No protocol version bump: the new field is optional both ways.

## D-129 - Text sent to AutoLISP has every control character escaped; a LISP error is answered at once

**Decided:** 2026-11-23, by session S3 of the 2026-11-23 wave ("Yes, next 10"). **Status:** in force; both parts tested offline only, live rows NOT RUN (NEEDS-CHECKING Group AW). Issues [#207](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/207) and [#157](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/157).

**Control characters (#207).** `lisp_string` escaped only backslash and quote, and its output is typed
into AutoCAD. A text value holding ESC ESC `(startapp ...)` newline could cancel the half-typed
expression and have the rest read as new input. Now every character below 0x20, and DEL, is written as an
AutoLISP escape: `\n`, `\r`, `\t`, and three-digit octal for the rest (`\033`; three digits always, so a
digit after it cannot join it). NUL, the C1 controls (U+0080 to U+009F), U+2028, U+2029 and a lone
surrogate have no octal escape (AutoLISP's stop at 0377) and no safe meaning on the command line:
they are **refused** with a plain message, nothing sent. All other Unicode (accents, Arabic,
Malayalam, Chinese, emoji) passes through as it did. The fix sits in `lisp_string`, so the batch tools
and `autocad_import_pdf` are covered at once; `lisp_path` got the same guard. The code of
`autocad_run_lisp` itself is guarded the same way in `acad/lisp_forms.py`: a control character inside a
string becomes an escape (a multi-line string in one's own code now works instead of typing Enter into
the command line), one outside a string, or a backslash right before one, is refused.
*Not done:* other tools that type text into the command line through `SendCommand` without
`lisp_string` were not reviewed (see the issue filed for them).

**LISP errors (#157).** The wrapper runs the code inside `vl-catch-all-apply` and writes the error
message to USERS1 behind the marker `~E~ `, in the same place a result goes. Chosen over the issue's
second variable because the server then reads one variable, as before: no extra read or set on a
busy AutoCAD, and every stand-in and busy-retry test keeps its shape. `send_lisp_pieces` stops at that
piece; the answer has `lisp_error` (AutoCAD's words), `result: null`, `timed_out: false`, the piece
number and what ran before it; `chunks_finished` does not count it; the first line is NOTHING CHANGED
when the plug-in counted nothing, else OUTCOME UNKNOWN, never DONE (`core/answers.py`).
`autocad_import_pdf` reads the same marker: an error up to its command is a plain refusal, never read as
an import. The cancel of a command left open, and USERS2, are unchanged and still written before USERS1,
so an error with a command left open reports both. The first form of the wrapper clears `heron:r` and
`heron:c`, so an expression AutoLISP cannot read can no longer hand back the previous call's value.
**One cost, decided:** the wrapper grew from about 244 to about 460 characters, and a ~2,400-character
call is known to answer only after the wait (known limit 3). `FORM_MAX_CHARS` went from 2,000 to 1,750
so the longest text sent stays no longer than before; a form of 1,750 to 2,000 characters is now
refused with "split it" instead of sent.
**Not proven:** a `(command ...)` inside `vl-catch-all-apply` (the issue warned it differs on some
versions) and a routine's own `*error*` handler, which the catch bypasses (NEEDS-CHECKING AW4, AW8).

## D-01 - Python server, AutoLISP for bulk work

**Decided:** 2026-08-25. **Status:** in force.
MCP must be served by an outside process, which AutoLISP cannot be. Python hosts the protocol and
typed single operations over COM; AutoLISP is generated for bulk creation and for what COM cannot
reach. Detail: [02](02-architecture.md#why-python-and-autolisp).

## D-02 - One COM worker thread, retry on busy for 10 s

**Decided:** 2026-08-25. **Status:** in force.
COM is apartment-threaded and AutoCAD rejects calls while busy. All COM work runs on one
`CoInitialize`d thread; `RPC_E_CALL_REJECTED` is retried for 10 s, then reported with "press Esc".

## D-03 - One tool call is one undo group; deletes need `confirm=true`

**Decided:** 2026-08-25. **Status:** in force.
Anything Claude does must be reversible with one Ctrl+Z, and nothing is deleted on a guess.

## D-04 - PDF export configures the layout, then plots with the path only

**Decided:** 2026-10-19. **Status:** in force.
The two-argument `PlotToFile(path, pc3)` fails on AutoCAD 2027. Set the layout to the pc3, extents,
fit and centre, plot with the path alone, restore the page setup. Pinned by `tests/test_export.py`.

## D-05 - Repository laid out in parts, like Heron AI

**Decided:** 2026-10-26, on Ajmal's instruction to "rearrange everything like Heron AI" without
changing Heron itself. **Status:** in force.
Folders: `src/autocad_mcp/` (server), `generators/` (was `drawings/source/`), `drawings/<PACKAGE>/`
(outputs only), `tools/` (was `scripts/`), `tests/`, `docs/`, `archive/`. Root carries README,
AGENTS, CONTRIBUTING, SECURITY, CHANGELOG, LICENSE, as Heron does. `src/` was **not** moved: the
editable install and three MCP configs point at it, and moving it means a reinstall
([05 §1](05-known-limits.md#1-reinstalling-while-the-server-runs)).
Heron AI was read for its structure only; nothing in it was changed.

## D-06 - Ruff checks the server, not the generators

**Decided:** 2026-10-26. **Status:** in force.
`generators/` and `archive/` are dense one-project drawing scripts with long data lines; they had 126
style findings and no functional ones. Ruff now excludes them (`pyproject.toml`) so CI guards the
server. Tidying the generators is on the [ROADMAP](ROADMAP.md).

## D-07 - Generator paths come from `generators/paths.py`

**Decided:** 2026-10-26. **Status:** in force.
Five scripts carried a typed `D:\...` path. They now import `SERVER`, `AHU_OUT`,
`CCTV_OUT`, `ENCL_OUT` from `paths.py`, worked out from the file's own location, so the repository
runs from any folder or PC.

## D-08 - Revit enclosure experiment archived, not deleted

**Decided:** 2026-10-26. **Status:** in force.
`drawings/revit_encl/` sent raw C# to Revit through Heron's bridge pipe. Ajmal stopped that task on
2026-10-22 and said Heron must be used through its own capabilities. Kept in `archive/revit_encl/`
for reference; never build on it.

## D-09 - Private GitHub repository, generated drawings included

**Decided:** 2026-10-26. **Status:** in force.
`Ajmalpshaik/AutoCAD-MCP`, private. DWG, PDF and PNG outputs are committed (about 10 MB) so the
packages are kept with the code that made them. AutoCAD `.bak` / `.dwl` files and the `.venv` are not.
Visibility superseded by [D-10](#d-10---repository-made-public); keeping drawings in git superseded
by [D-11](#d-11---generated-drawings-are-not-kept-in-git).

## D-10 - Repository made public

**Decided:** 2026-10-26, on Ajmal's instruction "make it public". **Status:** in force. Supersedes the
*private* part of D-09.
Checked before switching: no keys, passwords or e-mail addresses in the files or history; the CCTV
package uses a sample client; the pole-enclosure sheet's client, location and consultant are still
`TBC`. **When those TBCs are filled with a real client's details, think before committing them here:
the repository is public.**

## D-11 - Generated drawings are not kept in git

**Decided:** 2026-10-26, on Ajmal's instruction ("why you keep drawings on this repo?? ... remove
this"). **Status:** in force. Supersedes the *drawings included* part of D-09.
The DWG, PDF, PNG and LISP output can be made again from `generators/`, it was about 10 MB against a
small code base, and the pole-enclosure sheet is real site work that should not be public. The whole
`drawings/` folder is ignored (its README too, since 2026-10-26: an empty-looking folder on GitHub
helped nobody), and the files were **removed from the whole git history**
(rewritten and force-pushed the same day, while the repository was one day old with no other copies).
The files themselves stay on Ajmal's PC.

## D-12 - Heron AI for AutoCAD: same family, separate repository

**Decided:** 2026-10-26, with Ajmal ("Heron AI for AutoCAD", repository renamed `Heron-AutoCAD`).
**Status:** in force.
Heron AI's own decisions defer every non-Revit platform "until Revit works properly", and an AutoCAD
plug-in needs its own C# builds, so it lives here, separate. It carries Heron's name, ribbon, padlocks,
banner and wording so a modeller sees one product. When Heron's capability registry is ready, this
repository is offered as its AutoCAD adapter. Heron AI itself is not changed (its icon PNGs were
copied once, read only).

## D-13 - AutoCAD 2021 to 2027, three builds

**Decided:** 2026-10-26, Ajmal chose "2021 to 2027". **Status:** in force.
`net48` for 2021-2024 (R24), `net8.0-windows` for 2025-2026 (R25), `net10.0-windows` for 2027 (R26),
against Autodesk's `AutoCAD.NET` NuGet packages 24.0.0 / 25.0.1 / 26.0.0, in one `HeronAutoCAD.bundle`.
Only 2027 is on this PC: the other versions stay NO MACHINE in [NEEDS-CHECKING](NEEDS-CHECKING.md)
until someone runs them; the docs never claim them as working before that.

## D-14 - The plug-in guards, COM draws

**Decided:** 2026-10-26, Ajmal chose this over rewriting every tool in C#. **Status:** in force.
The plug-in owns connection, padlocks, banner and Keep or Discard; the Python server keeps its COM
tools and asks the plug-in `begin` / `end` / `ask_keep` around every call, from one place
(`tool_errors` -> `core/gate.py`). Tools can move into the plug-in later, one at a time; since
D-40 the plug-in does the operations COM has no call for.
Known limit: COM stays reachable by other programs; the guard binds Heron, not the whole PC.

## D-15 - A write AutoCAD interrupted is never re-run

**Decided:** 2026-10-26. **Status:** in force.
The busy-retry loop re-ran a whole tool. Once `undo_mark` has started a write, a busy signal now
raises `OutcomeUnknown` ("read the drawing back before retrying") instead, so nothing is drawn twice.
Gap: `send_command` / `run_lisp` paths that manage their own undo do not mark the write; on the
[ROADMAP](ROADMAP.md).

## D-16 - A broken padlock file means padlocks off, banner on

**Decided:** 2026-10-26. **Status:** in force.
An unreadable `heron-autocad.config` turns every padlock off (fail closed) but keeps the activity
banner on, because the banner is what shows the modeller that Heron is working.

## D-131 - Only this Windows user's AutoCAD stops the setup; checksums use LF; the bundle has no .pdb

**Decided:** 2026-11-23, Ajmal's "Yes, next 10"; closes
[#185](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/185) and
[#232](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/232). **Status:** in force; offline tests
(`tests/test_installer_polish.py`, `tests/test_installer.py`) and `Check-Setup.ps1` in `release.yml`;
the live row on a shared server (AY1) NOT RUN.

- **#185.** The "is AutoCAD running" check in `Install.ps1` and in the Inno setup counts an `acad.exe`
  only when its owner (Windows' `Win32_Process.GetOwner`) is the user running the install. It does not
  filter by session: your own AutoCAD left in a disconnected session of yours still holds your plug-in
  files, so it still stops the install. An owner Windows will not say is treated as ours (the setup),
  or as ours only from our own session (`Install.ps1`); a process list that cannot be read at all falls
  back to "any acad.exe", so the check refuses too often rather than too rarely. The server check
  (`autocad-mcp.exe` in Heron's folder) is unchanged.
- **#232.** `checksums.txt` is written with LF line endings, so `sha256sum -c` works off Windows. The
  `.pdb` debug files are left out of the plug-in bundle (`build_plugin.make_bundle`); `make_release.py`
  stops the build if one is in the release folder, and `Check-Setup.ps1` fails if one is in the release
  folder or the installed plug-in, or if `checksums.txt` has a carriage return.
- No version bump: this ships with the next release.

## D-127 - Block counts are read by the plug-in in one go; every dynamic property value carries its type

**Decided:** 2026-11-23, on issues #192 and #194 (ranks 1 and 3 of #74), under D-114. **Status:** in
force. `autocad_count_blocks` asks the plug-in's `block_references` and `autocad_list_blocks` asks
`block_definitions`, both at Read; COM stays the fallback, as D-114 sets out. The rules:
(1) **Raw facts, one builder.** `block_references` sends each selected block reference in the order
selected (the INSERT filter COM selects with), with its real name (COM's EffectiveName: the dynamic
block's own name for a `*U` copy, the reference's name when that is blank), its layer and every
dynamic property in AutoCAD's order as `[name, read_only, kind, value]`; with `nested`, the block
references inside each definition that is neither a layout nor an xref. `block_definitions` sends
each named definition's entity count, xref flag and path, dynamic flag and attribute tags, and with
`counts` the references per real name in their own case. The server picks the visibility state and
the properties counted by (`takeoff.block_ref`), skips and orders the listing
(`layers.block_info`) and matches names without case with the same code as for COM. The plug-in
skips only what the listing never shows anyway: layouts and names starting `*`.
(2) **A value goes with its type.** The plug-in's JSON writes a whole-number double as `50`, which
Python reads as an int while COM gives `50.0`, so a count by size would split in two. Each value is
`real`, `int`, `text`, `point`, `none`, `error` (AutoCAD would not give it) or `other` (a type the
server does not know). The server turns each back into COM's type. A value it needs that is
`other` sends the whole read to COM; an `error` it needs skips that reference, as a failed COM read
does. A value it does not need (read-only, not a visibility state) is never looked at, as over COM.
(3) **An older plug-in.** No new version constant: 1.8.0 and 1.8.1 pass `READS_SINCE` but say they
do not have these operations, and `faster_read` reads that as "use COM" (one wasted pipe call). The
release that carries them is not known yet, so `bridge.NEWER_READS` names them, and the capability
manifest gives these two tools no "faster from" version until the release is named. An answer
without the `children` or `instances` it was asked for, or of the wrong shape, is not used.
Rejected: a reply grouped by identical references (smaller, but its order differs from COM's, so
"same answer" would rest on an argument instead of a test); counting in the plug-in by block name
(`*U` copies and the server's case rules would differ). Live rows: Group AU, all NOT RUN.

## D-126 - The setup finds the Claude app's own Claude Code and settings, and never replaces an entry

**Decided:** 2026-11-22, after AK13 failed with setup 1.8.0 on a PC where Claude is only the
Claude desktop app ([#233](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/233)); Ajmal said
"Yes, fix #233" and ship it as 1.8.1. **Status:** in force; offline tests
(`tests/test_install_connect.py`) and `Check-Setup.ps1` in `release.yml`; on the owner's PC AK15
(dry run) and AK16 (the Code tab connected, his source folder still on its `.venv` server) PASS;
AK13 (a whole setup on a Claude-app-only PC) NOT RUN.

`Install.ps1 -Connect` looked only for a `claude` command and for `%APPDATA%\Claude`. The Microsoft
Store Claude app has neither: its Code tab runs its own `claude.exe` from
`%LOCALAPPDATA%\Claude-Data\<package>\claude-code\<version>\...`, it keeps
`claude_desktop_config.json` in `%LOCALAPPDATA%\Claude-Data\<package>`, and the `%APPDATA%\Claude`
a program inside the app sees is its private copy, holding only a `.user-data-left.<package>` note.
Seen on the owner's PC, from a terminal outside the app, which sees the real disk.

- **Claude Code** is found as the `claude` command (never a Windows app alias), then
  `%USERPROFILE%\.local\bin\claude.exe`, then the newest `claude.exe` under a Claude app data
  folder's `claude-code`. The entry is added with that program's own
  `claude mcp add --scope user autocad -- <server>`, run from Heron's folder, never by editing
  `.claude.json`: running Claude sessions write that file all the time. It is read back after, and
  "connected" is said only when it starts this server.
- **Claude Desktop**: `claude_desktop_config.json` in each app data folder that has one
  (`%LOCALAPPDATA%\Claude-Data\*`, and an older Store app's
  `Packages\AnthropicPBC.Claude_*\LocalCache\Roaming\Claude`), and `%APPDATA%\Claude` as before. A folder with a `.user-data-left.*` note is
  skipped. **While the app holds its `lockfile` (it is open) its file is not written**: the app
  rewrites that file itself. The Code tab is connected anyway, through `claude mcp add`. Written
  with `ConvertTo-Json -Depth 100`, not 10, so the app's deeper settings come back whole.
- **An `autocad` entry already there is never replaced** (1.8.0 replaced it): it is left and named.
  **Only an entry that starts this server is removed** (1.8.0 removed any `autocad`, in every
  scope), so a developer's `.venv` entry survives an uninstall.
- Every file is saved as `<name>.heron-backup` just before it changes, and only then.
- Nothing found: the report gives the exact entry and where it goes, instead of "not found, skipped".
- `-DryRun` with `-Connect` or `-Disconnect` says what would change and changes nothing; it runs
  even with AutoCAD open, since it changes nothing.
- `.claude.json` is read with .NET's `JavaScriptSerializer`: Windows PowerShell's `ConvertFrom-Json`
  refuses keys that differ only in case, which project folders on Windows can be.

Not done: no Start menu entry to connect again (running the setup again does it), and nothing reads
`CLAUDE_CONFIG_DIR` beyond where `.claude.json` is.

## D-125 - Sheets follow the tab on screen and are never left turned; a tab switch is not an erase

**Decided:** 2026-11-22, after the SAC2 split AC set was drawn live (AutoCAD 2027, server 1.10.1,
plug-in 1.8.0). **Status:** in force; live rows AF19-AF24, all NOT RUN. Five things went wrong:

- **Every viewport was refused** "AutoCAD refused it (InvalidInput)". The add-in log named the line:
  `Viewport.StandardScale = CustomScale`, which AutoCAD refuses (custom is what `CustomScale` sets by
  itself). The line is gone. Until a plug-in with that fix is installed, the server makes the
  viewport over COM (row D16's PASS route) when the plug-in's answer is "AutoCAD refused it (" -
  the plug-in aborted, so nothing is made twice. A clipped viewport (plug-in only) and Heron's own
  refusals (padlock, bad layer name, HERONSTOP) are still the answer. The MVIEW + ZOOM xp LISP that
  worked by hand is not built in: it needs Admin and leaves a command open if one prompt is wrong.
- **An A1 landscape sheet read back 594 x 841 with a 90 degree plot.** A new layout kept the
  template's plot rotation while taking the 841 x 594 medium. The medium is already picked the
  right way round, so a new sheet's plot is now **never turned** (`SheetMath.PlotTurned` /
  `plot_turned`: only a medium the plotter offers one way round only is turned), in the plug-in,
  in `autocad_page_setup` (when an orientation is passed) and, for plug-in 1.8.0, by the server
  afterwards over COM; a busy AutoCAD there is a note, never a failure of a sheet already made.
  `orientation` alone now turns the same sheet size round instead of being ignored. A turned sheet
  says so (`plot_turned_note`) and a sheet not the way round asked is warned. **Left open on
  purpose:** for a sheet that *is* turned, the plug-in's read swaps the sides (Autodesk's
  GetMaximumExtents rule) and the COM read does not. The one live fact (841 x 594 on screen at 90
  degrees) agrees with the COM read, so it is not changed blind; AF20 and AF21 decide which side
  is wrong. New sheets are not turned, so both agree on them.
- **The preview plotted SAC2-102 while SAC2-104 was on screen.** COM's `ActiveLayout` had not
  followed the tab the plug-in put up. The preview, the PDF export and every sheet tool with no
  layout named now take the tab from CTAB, and a plot first makes that tab COM's active one (it is
  already on screen, so nothing visible changes) and says so (`layout_note`).
- **A run_lisp that only set CTAB said "8 changed, 1 erased" and asked the erase question.**
  AutoCAD turns viewports off and on, and may erase and remake a sheet's paper-space viewport, as it
  switches tabs. Between AutoCAD's "CTAB changing" and "CTAB changed" events (`TabSwitchWindow`,
  a window that shuts by itself after 5 s) the add-in leaves **viewports** out of the change count;
  every other object is still counted, so a lost event can never hide a real erase of the
  modeller's work. Which object was erased on 2026-11-22 was not logged (the modeller
  kept it erased); AF23 records it. `JobChanges` itself is not changed.
- **`dimension_run` mode='overall' said `"total": 0`.** The total added up chain dimensions only;
  it is now the chain's sum, or else the longest dimension in the run (`run_total`).

The P-trap block whose polyline looked grey was checked: `autocad_make_block` copies the members
as they are and sets only the insert's layer, so it changes no member's colour or layer. A member
on layer 0 or ByBlock takes the insert's layer (the current one when `layer` is not given), and a
thin line in a preview can look grey. AF24 checks it once; nothing was changed for it.

## D-120 - A layer standard is a CSV the office fills on its own PC; Heron ships only a generic example

**Decided:** 2026-11-22, for issue #70. **Status:** in force; live rows Group AT, all NOT RUN. Builds
on D-92 (the reference drawing) and D-64 (a pass says against what).
The owner's office layer standard cannot go into this public repository, and his list is not
available here anyway. So the standard is a **rule file the office fills**, and Heron ships only an
example:
- **The format** (`acad/layer_standard.py`): one row per layer, columns `layer, color, linetype,
  lineweight, plot, description, replaces, required`. A layer is a full name or a pattern with `*`
  and `?` (`M-*-IDEN`: checked, never a target). `replaces` is the old layer names the row takes
  over, separated by `;`. A blank cell is not checked. `# name:`, `# name_pattern:` (a regular
  expression for layers the list does not name) and `# example: yes` are read from `#` lines. The
  same rows as JSON are what Heron keeps once a CSV is imported. Colours are the AutoCAD Color
  Index (1-255) or a name; a true colour is refused in plain words, not guessed.
- **A CSV, because that is what the owner has.** His list is in Excel; Excel saves CSV with a BOM,
  in the Windows code page, or with `;` in some regions: all three read. A CSV with any problem
  imports nothing, and every problem is named with its row number at once.
- **Where it lives, and which wins:** a file the modeller names in the call (`layer_standard=
  "S:\CAD\layers.csv"`), else the office standard imported on this PC
  (`%LOCALAPPDATA%\Heron\autocad\standards\office-layers.json`, the previous one kept beside it),
  else the generic MEP example in `src/autocad_mcp/data/layer-standard-example-mep.csv`.
  `autocad_layer_standard` writes only that folder and reads only the CSV it is given, never
  AutoCAD: it is a Read tool that answers with AutoCAD closed (`NO_AUTOCAD_TOOLS`), as
  `autocad_checklist`'s own lists need no padlock (D-52).
- **`office` with none loaded never passes.** A check falls back to the example so the findings
  are still useful, but `passed` is null unless another rule failed: the modeller asked about his
  office's standard, which is not there (D-64). A **remap** with none loaded is refused: it would
  move objects onto layers nobody chose. `example` must be said by name to remap with it.
- **The example is generic and says so**: mechanical, plumbing, fire and electrical layers in the
  discipline-major-minor style of the US National CAD Standard's layer guidelines, picked for the
  example and not copied from that list; marked `# example: yes`, which `import` refuses, so it can
  never become an office's standard by accident.
- **The remap from a standard**: first every standard layer as itself (what is on it stays, the
  layer gets the standard's colour, linetype, lineweight, plot and description), then every pattern
  row as a **keep** rule (a new remap key, `keep: true` in place of a target `layer`: what it
  matches stays on its own layer, which gets the row's properties), so a layer the check accepts
  through a pattern is never taken by an old name such as `*CHWS*`; then each old name a row
  replaces, in file order, matched on the **layer** only, never a block's name. A plain old name a
  pattern row covers is refused at import, as one that is a standard layer is.
- **Left for later, on a need:** true colours, transparency and plot style names in the standard;
  keeping the standard on a shared office folder as the check lists do (D-93) - for now each PC
  imports the CSV.

## D-122 - Heron AI gets a capability manifest made from the code; its registry is not built yet

**Decided:** 2026-11-22, for issue #75 (D-12). **Status:** in force; no runtime change, no live rows.
D-12 offers this repository to Heron AI for Revit as its AutoCAD side once Heron's capability
registry is ready. That registry does not exist yet, and Heron AI is never edited from here, so
this side does only what it can on its own:
- **A manifest, not a second list.** `tools/export_capabilities.py` writes `dist/capabilities.json`
  from the live registry, `core/risk.py`, the tools' own code and `docs/NEEDS-CHECKING.md`: each
  tool's padlock, kind, `Use when` lines, inputs, what it needs of the plug-in and its proof state.
  Nothing in it is typed by hand, so it cannot drift. It is not kept in git (other sessions add
  tools all day; a committed copy would be stale or a merge conflict on every PR); every release
  zip carries it instead.
- **Proven means a PASS row that names the tool.** A row that says "draw a line" in words does not
  count: the safe way round. PASS / PARTLY / NOT RUN / FAIL / NO ROW, with the rows, so a registry
  can tell proven tools from unproven ones.
- **The plug-in a tool needs is read from its code** (`ast`): reaching `in_plugin` or
  `plugin_runner` means the plug-in does part of the work; reaching only the faster reads, quiet
  input or a named button means it is used when there; anything else is only gated. The operation
  names are checked against `PluginOperations.cs`. Which plug-in release first had each operation
  is not recorded, so `version_needed` is the plug-in built from the same code.
- **The gate and padlocks stay in the AutoCAD plug-in** (D-14, D-59). Heron AI would be one more
  MCP caller of the same server.
- **Fixed on the way:** `autocad_list_materials` only reads but was not marked read-only for MCP
  clients; it is now, and a test keeps every Read tool marked so (except `autocad_project_notes`
  and `autocad_use_autocad`, which keep notes and the chosen AutoCAD).
- **Rejected for now:** an `autocad://capabilities` resource. It would be runtime behaviour, and
  the register it reads is not in an installed server; it comes when Heron's registry asks for a
  live answer. Issue #75 stays open until Heron's registry lists these tools.
  Design and the steps: [14](14-heron-ai-adapter.md).

## D-123 - The erase question can be switched off in Settings; it is on at every AutoCAD start

**Decided:** 2026-11-22 by Ajmal PS. **Status:** in force; amends D-50 (the erase question) and adds a
fifth switch to D-44's Settings window. D-59 stands: nothing is read from or written to a file.
While Claude re-placed labels and dimensions it had just drawn on a split AC detail set, every
delete-and-redraw brought up "Heron erased 2 objects" (D-50). Ajmal asked for a setting so it does not
ask every time.
- **A fifth switch in Settings: "Ask before keeping erased objects"** (`Padlock.EraseQuestion`, and the
  command `HERONASKERASE`). ON (green, as Ask to Keep) asks as before; OFF keeps what a job erases
  without the box. Like Ask to Keep, switching the question **off** is the risky side, so that is what
  asks first ("Stop asking before keeping erased objects?"); switching it back on never asks.
- **In memory only; no file remembers it.** Any file or registry key the modeller's account can
  write, a chat can write too, and a chat that can switch the erase question off approves its own
  deletes, which is exactly what D-50 and D-59 stop.
- **Remembered only through the administrator's key** (Ajmal chose this, 2026-11-22): DWORD
  `AskBeforeErasing` = 0 under `HKLM\SOFTWARE\Policies\Heron\AutoCAD` (D-60's key) starts the erase
  question **off** at every AutoCAD start on that PC. Only an administrator can write HKLM, so a chat
  (which never runs elevated) cannot. It is **not a hold**: the modeller can click it on, and a
  click wins until AutoCAD restarts. Until a click it follows the key as it is now, so setting or
  deleting the value applies at the next job. Any other value, or none, starts it on. Settings says
  "This PC's administrator setting starts it off"; the answer's note names the key (`offBy:
  "policy"` from the plug-in), never Settings.
- **The plug-in decides, not the server.** The server still asks `ask_erase` after every job that
  erased something; `BridgeProtocol.AskErase` reads the switch and, when it is off, answers
  `keep_erased` with `"asked": false` without showing the box. A Read or View job still cannot ask.
- **The answer stays honest (D-62).** The first line still counts what was erased ("DONE - 0 added, 0
  changed, 2 erased."); the note says they stay erased **without asking** because the erase question
  is off in Settings, and never "the modeller chose". `ping` reports the switch (`eraseQuestion`);
  a plug-in of 1.8.0 or older does not send `asked` or `eraseQuestion`, and is read as asking, which
  it always does.
- **Unchanged:** Keep or Discard (Ask to Keep on) still covers an erase; a dry run still takes it all
  back; `autocad_undo_last` still asks nothing. Ctrl+Z still brings back what a job erased.

## D-124 - The Activity palette shows Select, Zoom and Undo only where they can act

**Decided:** 2026-11-22, from Ajmal's report: a "Save Drawing ... done, made 0, changed 0, erased
0" card offered Select, Zoom and Undo. **Status:** in force (built and tested offline; live rows
X26-X28 in [NEEDS-CHECKING group X](NEEDS-CHECKING.md), NOT RUN); refines D-68.
Every finished card used to carry all three buttons, and a press on a save or an export only said
"nothing to show" or "a raw command is never undone here". Now each card gets only the buttons that
can act, decided by `PaletteRows.Buttons` in the bridge (tested offline), and a card with none gets
no button row at all (hidden, not greyed).
- **Select and Zoom** when the job has objects to show (what it made or changed, `ShownHandles`),
  is not running, was not undone from the palette and was not discarded. A failed or "outcome
  unknown" job that left objects keeps them, as `CanShow` already allowed.
- **A dry run gets no buttons.** The server ends it as `dry_run` (D-63) with the counts of what it
  took back, so its handles point at objects already gone. `CanShow` now refuses it too ("This was
  a dry run: Heron took it back at once ..."), and its card reads "dry run, taken back" instead of
  "stopped (dry_run)".
- **Undo** only on Heron's **newest** job, and only when it is a Change job (never a save, export,
  publish, raw command or AutoLISP) that ended `done`, was counted and changed something, is not
  itself an undo, and, with no UNDO mark, has no Heron zoom or show since: exactly the parts of
  D-54's rule in `CanUndo` that depend on the job alone.
- **Still checked on the press, with the reason said:** another job running, an Undo already
  waiting, the job's drawing not in front, a change by the modeller since, and UNDOCTL. They can
  change without the list being drawn again, so hiding on them could show a stale button or hide a
  good one. Every input of the new rule (a job beginning or ending, an Undo) already redraws the list.
- A test pins the two together: for each kind of job, as Heron's newest, a button shows exactly
  when its press, with nothing else in the way, would be allowed.
- **Number:** D-123 went to the erase-question switch, made the same day in a parallel pull request.

## D-113 - Offset, taper, move and delete faces, imprint and separate are plug-in operations; one face tool with an action

**Decided:** 2026-11-21, for issue #184 (part 3 of #119). **Status:** in force (built and tested
offline; live rows in [NEEDS-CHECKING group AR](NEEDS-CHECKING.md), NOT RUN); extends D-40. COM has
none of SOLIDEDIT's face or body options, so each is a listed plug-in operation, Change level, one
transaction: `offset_faces` (`Solid3d.OffsetFaces`), `taper_faces` (`TaperFaces`), `move_faces`
(`TransformFaces` with a plain move), `delete_faces` (`RemoveFaces`), `imprint_solid`
(`ImprintEntity`) and `separate_solid` (`SeparateBody`). Every call was checked in Autodesk's AutoCAD
.NET reference (the AutoCAD.NET package's own documentation file) before it was written, and the
plug-in compiles for all three builds.

- **Faces are picked as the other solid edits pick them**, from the Brep built from the solid's
  FullSubentityPath (the D-40 fix): a word that goes by the solid's box, or the numbers
  `autocad_list_solid_faces_and_edges` gives. The four face edits are **one tool**,
  `autocad_edit_solid_faces`, with an `action`: they take the same solid and the same faces, and
  four more tools of nearly one shape would make the list harder to search. An option the action
  does not take is refused, never quietly ignored.
- **Taper pivots at the bottom of the picked faces** unless a base point is given: the plane square
  to the draft direction (up by default) through their lowest point, so the bottom edges stay where
  they are, as SOLIDEDIT Taper does from a base point at the bottom. Which way a positive angle
  leans is SOLIDEDIT's (in) by intent but not proven for the API: the answer carries the volume
  before and after, and row AR9 settles it. Rotating faces (SOLIDEDIT Face Rotate) is not built:
  it was not in #119; `TransformFaces` takes a rotation, so it is a small step later.
- **Imprint keeps the objects**, as SOLIDEDIT does by default; erasing them goes through Heron's
  own erase, which asks. The tool counts the faces after (a second, read-only call), because an
  object that does not touch the solid imprints nothing and AutoCAD does not say so.
- **Separate** leaves the solid holding one piece and adds the others as new solids with its
  properties (`SetPropertiesFrom`). A solid that is one piece already is refused, nothing changed.

Rejected: typing SOLIDEDIT (it waits for picks on screen, as D-40 found for FILLETEDGE); one
operation that takes any face edit by name (each is listed and checked on its own, as D-40 asks).

## D-112 - A pyramid is AutoCAD's CreatePyramid, turned and placed; a polysolid is built, because the API has none

**Decided:** 2026-11-21, for issues #182 and #183 (part 3 of #119). **Status:** in force (built and
tested offline; live rows in [NEEDS-CHECKING group AR](NEEDS-CHECKING.md), NOT RUN); extends D-40.
Neither PYRAMID nor POLYSOLID has an ActiveX call, so both are plug-in operations (`add_pyramid`,
`add_polysolid`), Change level, one transaction, in their own add-in file (`SolidPrimitives.cs`).

- **Pyramid.** `Solid3d.CreatePyramid(height, sides, radius, topRadius)`. Autodesk's reference says
  the radii are of the circle **inside** the polygon (to the middle of a side) and that the solid is
  made about the origin, half way up. Heron does not lean on the rest: it reads the corners AutoCAD
  made (a Brep of the solid before it is in the drawing: only points are needed), turns the solid
  so one side faces the front (as a box sits, as `autocad_add_solid` places its shapes), and moves
  it so the base point is the centre of its base. If the corners say the radius was read another
  way, it is made again to the size asked for. A hopper (top wider than the base) is made the usual
  way up and turned over. `radius_to='corner'` takes a size across the corners. 3 to 32 sides, as
  PYRAMID allows. The answer gives the volume AutoCAD measured and the one the sizes should give.
- **Polysolid.** Checked in the reference: `Solid3d` has no polysolid call. So Heron builds the
  same solid: the path offset to each face of the wall (`GetOffsetCurvesGivenPlaneNormal`), the two
  joined at the ends (an open path) or one ring inside the other (a closed one), made a region and
  extruded straight up. The path must be flat in plan and is kept (as DELOBJ off). Which way
  AutoCAD's offset goes is read off the path, never assumed: the offset point nearest a point just
  along the path from its start is on its left or its right. `side` is center, left or right (looking
  along the path from its start), or inside / outside of a closed path, worked out from which way
  the path runs. A path that turns tighter than the wall is wide, or crosses itself, is refused.
  Points can stand in for a path; they make a temporary polyline that is never added. A path that
  ends where it starts but is not closed (PLINE back to the first point without C) is closed on a
  copy; the drawing's polyline is left as drawn. Fixes from an independent review: that case, a
  probe for the offset's direction kept small so a small ring cannot fail it, and the open wall's
  ends joined to the nearer ends.
- The sums (pyramid turn and volume, left of a path, inside of a ring) are pure, in
  `Bridge/SolidShapeMath.cs`, and tested offline.

Rejected: typing POLYSOLID (it waits for points or an object picked on screen); a sweep of a
rectangle along the path (corners and arcs come out less predictable than an offset outline, and a
closed path needs its own case anyway).

## D-106 - PDF Import types -PDFIMPORT with every answer in one form, through autocad_run_lisp's sender

**Decided:** 2026-11-21, for issue #113. **Status:** in force; live rows Group AO, all NOT RUN.
`autocad_import_pdf` (Change) brings one page of a PDF in as lines, text and hatches.
- **No API.** Neither COM nor .NET has a PDF import (Autodesk on its .NET forum, 2019; nothing
  since). Attaching an underlay and converting it in the plug-in is no better: it still has to run
  the same command, with more questions (area, then Keep / Detach / Unload). So the command is
  typed, as the ribbon audit said ([12](12-autocad-ribbon-coverage.md)).
- **One form, every answer.** `(command "_.-PDFIMPORT" "_File" <path>)`, then page, point, scale
  and angle, each given only while CMDNAMES still says PDFIMPORT, so a command that ends early
  never gets the rest typed at the Command prompt. The path is one LISP string, so a space in it is not an Enter; the point is a LISP
  list in the current UCS; the angle is degrees, with AUNITS, ANGBASE and ANGDIR set to 0 for the
  call. It goes through `advanced.send_lisp_pieces`, the sender `autocad_run_lisp` now uses too:
  object snaps off, a command still asking is cancelled and named (known limit 21), the pieces
  after it are not sent, one undo step. Nothing is loaded from a file (D-21).
- **Checked first, refused plainly:** a missing file, one not a PDF inside, a page past the last
  (read only from the page tree's root, in the file or its object streams; anything less sure means
  AutoCAD answers), a release not 2021-2027 (ACADVER: an answer to the wrong question lands at the
  next prompt), an AutoCAD with no PDFIMPORTMODE, a tilted or flipped UCS. A busy AutoCAD is asked
  again, never called "no PDF Import"; a setting it was too busy to put back is named, and then the
  call is not asked again (it would read Heron's values as his).
- **What comes in** is set for the call and put back: FILEDIA 0 (the file name on the command
  line), PDFIMPORTFILTER from `what` (bits leave out 1 geometry, 2 TrueType text, 4 fills; 8
  pictures always: AutoCAD writes each picture out as a file, which a Change tool must not do),
  PDFIMPORTMODE with bit 1 (one block) off and bit 8 (fills as hatches) on, his lineweight and join
  bits kept.
- **What came in** is walked in LISP from the object that was last before the command: counted
  by type, boxed, and moved onto `layer` if given (made only after the command finished, so a
  cancelled import leaves no layer). The PDF layers AutoCAD made are named, for a purge.
- **Not proven:** the six questions and the variable bits were read from Autodesk's help through a
  search, because help.autodesk.com could not be opened from this session; whether a one-page PDF
  still asks for the page is the first thing AO1 checks. How big a page comes in at scale 1 is not
  said until AO9 measures it.
- **By hand**, if a row fails: Insert > Import > PDF Import, pick the file and the page, untick
  Specify insertion point on-screen or pick it, set the layers option, OK.

## D-118 - The live-check runner measures the later groups, never moves a padlock, never answers a box

**Decided:** 2026-11-21. **Status:** in force. Adds to the runner's own design (`tools/live_check.py`,
groups D, E and F).
`tools/live_check.py` now also measures the rows of groups M to Z, AA to AP and RV that a script can
judge: a count, a size, a refusal's words, a value read back with another tool. One file per area
(`live_check_edits.py` AA, `live_check_layers.py` AB, `live_check_blocks.py` AC and Y,
`live_check_render.py` AE, `live_check_drawing.py` AP and AM, `live_check_mep3d.py` AH, `live_check_styles.py` AN and AL, `live_check_ribbon2.py` AQ, `live_check_cleanup.py` AD, `live_check_reads.py` AS and AO,
`live_check_heron.py` M to Z, AG, AJ and RV), sharing `live_common.py`.
- **The padlocks come first, and are only read.** Since D-59 every AutoCAD starts with them off. The
  runner reads them from the plug-in before anything else: Changes off stops it with "Turn Changes on
  in Settings", Ask to Keep on stops it too (every change would wait for a click the runner cannot
  give). Nothing is run and nothing is written. It never types HERONCHANGES or anything like it.
- **A row may need Admin or Publish on, or off** (`needs` on the row). When the padlock is not so, the
  row is said as "not run this time: it needs ..." and its result in the register is left alone.
- **A NOT RUN reason never wipes a result written by hand.** It is written only over a row that says
  NOT RUN already; a PASS, a FAIL or NO MACHINE stays (`live_results.kept_by_hand`). Before this, the
  by-eye reasons of D12 and D20 would have overwritten their hand-recorded results.
- **A row that erases is not scripted.** Erasing an object (or a layer: the plug-in counts symbol table
  records) brings up Heron's "keep them erased?" box (D-50), which the runner cannot answer. Such rows,
  and rows needing an eye, a click in a Heron window, a restart, the registry, a second AutoCAD or
  HERONSTOP, are NOT RUN with the reason `--list` prints. A few older D-F rows erase too (a boolean, a
  slice): the run then waits for that box, and the runner says so before it starts.
- **Its own drawings only.** Rows that need a saved drawing save the scratch drawing, or another new
  one, into the runner's own folder in %TEMP%; everything it opened is closed without saving and the
  folder removed at the end. A check list, saved command or project note a row makes has an `lc-`
  name and is deleted by the same row. "By hand" steps (a line the modeller draws, a true colour set
  in Properties) are done straight over COM, outside Heron, and named as such.
- **Offline, every check is judged both ways.** `tests/live_fakes.py` plays recorded answers into each
  check, binding every call's arguments against the real tool, and failing on any call not recorded;
  each new row has a good recording that must PASS and a bad one that must FAIL. That proves the
  judging and the arguments, not AutoCAD.
- **Found on the way:** V1, V4 and V7 send OPEN, CLOSE and PURGE through `autocad_send_command`, which
  refuses all three before sending, so their box can never open ([#213](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/213)).
## D-116 - What the review of the 2026-11-21 merges changed, and what it left to issues

**Decided:** 2026-11-21, review of PRs #99 onward (PR #186). **Status:** in force; adds to D-29, D-66,
D-69 / D-75, which stand. Nothing Ajmal decided changes (D-59, D-60, D-73, #158).
- **A sequence step may not move the work** (D-29): `autocad_switch_drawing`, `open_drawing`,
  `create_drawing`, `check_folder`, `use_autocad` and `undo_last` are refused as steps, before
  anything runs. Inside a sequence the gate checked one drawing and put its UNDO mark there, so a
  later step must land in that drawing; `undo_last` as a step would take back the sequence's own work.
- **The dialog watch forgets a job whose end never came** (D-66, D-74): a new job's begin drops an
  earlier one (one job runs at a time in an AutoCAD), and a job older than 20 minutes stops counting.
  Before, a server stopped mid-job left the watch on outside any job and an Admin job's named
  button armed for later jobs.
- **Excel** (D-69, D-75): an error cell (`#N/A`) is never written; exported data cells are formatted
  as Text, so Excel keeps what the modeller types ("0051", "1:100"); a row is named by its Excel row
  number; a cell reference with no column letter is refused, as D-75 already said.
- **Checks that could pass for the wrong reason:** the tool-finder floors are back at the margin
  their comment states, a tool listed under two levels in `core/risk.py` fails the structure check,
  and the folder-close test now reaches the code it tests.
- **Left to issues, in areas other sessions are changing:** #189-#191 and #206-#212 (the palette
  Undo's guessed mark and the batch text escape first). Live rows: Group RV (NOT RUN).

## D-114 - A read over the whole drawing may move into the plug-in for speed; COM stays the fallback

**Decided:** 2026-11-21, on issue #74 ("move tools into the plug-in one at a time where it pays
off, keeping COM as the fallback"). **Status:** in force; extends D-14 and D-40. D-40 moved a job
into the plug-in only when COM has no call for it. Now a tool may also move when COM can do it but
only one round trip per object: a read over the whole drawing or a layer, and later a change that
needs one transaction. The first two: `autocad_list_entities(summary_only=true)` (plug-in operation
`count_entities`) and `autocad_get_extents(layer=...)` (`entity_extents`), both at Read. The rules:
(1) the plug-in selects with the same DXF filter COM selects with (`acad/selection.filter_pairs`,
all of the drawing as ssget "X" takes it) and hands back raw facts: the class name COM gives as
ObjectName, the layer, unrounded corners. The server builds the answer from either path with the
same code, so it is the same either way; offline tests compare the two as text. (2) COM is kept,
and used when the plug-in is not in the job, is older than `READS_SINCE` (1.8.0, read from its
address file), says it does not have the operation, or could not do the read. A stop, "Outcome
unknown" or another chat's hold is said, never read again over COM. (3) The answer does not say
which path read it, so a chat never acts differently because of it; the plug-in's log names each
operation, for the live check. (4) One tool at a time, each with its own issue and PR, in the order
of [13](13-moving-tools-into-the-plug-in.md), and never a tool another session is changing.
`READS_SINCE` assumes the release that carries these reads is 1.8.0; a test fails if the plug-in
version is bumped to anything between. Rejected: a general "read any property of every object"
request (a second COM in JSON, with nothing to check what it reads), and dropping the COM path (an
older plug-in, or one whose read fails, would lose a tool that worked). Also from this: a layer
holding only rays or construction lines now says it has no extents, on both paths, instead of
answering Infinity.

**Added 2026-11-22 (#193):** `autocad_drawing_report`'s model space count goes the same way:
`count_entities` with `space: model` walks model space in COM's own order with the same cut-off,
and its answer says `"space": "model"`; an answer without it (a plug-in that ignored the option)
is not used, and COM counts instead.

## D-111 - Tiled viewports and hyperlinks are COM; DWF goes the PDF way; the geographic location is the plug-in's and shares the sun's place

**Decided:** 2026-11-21, part 2 of issue #119, split into #176, #178, #179 and #180. **Status:** in
force.
- **Tiled model viewports** (`autocad_tiled_viewports`, #176, a **View** tool: the screen, not the
  drawing, so no Changes padlock). COM: `Viewports.Add("Heron")`, the view on screen copied onto it,
  `Split(n)`, then `ActiveViewport =` it (a split shows only once its viewport is made active).
  The named configuration "Heron" is kept (VPORTS > Named) and replaced the next time; it is not
  deleted after use, as deleting a configuration just made active is untried. The
  `AcViewportSplitType` numbers (two horizontal 0 ... four 8) were read from Autodesk's own interop
  assembly (`Autodesk.AutoCAD.Interop.Common`, AutoCAD 2025), not guessed. The answer reads the
  `*Active` tiles' corners back and `acad/tiles.py` says in words what AutoCAD built; a split that
  came out another way is a warning. Model tab only: on a layout it is refused and points at
  `autocad_add_viewport` (paper space belongs to the sheets tools). First named
  `autocad_model_viewports`: the word "model" then won searches like "show me the model from the
  south west", so it is `autocad_tiled_viewports`.
- **Hyperlinks** (`autocad_hyperlinks` Change, `autocad_list_hyperlinks` Read, #178). COM: each
  object's `Hyperlinks` (`Add(url, description, location)`, `Item`, `Delete`; checked in the same
  interop assembly). One link per object, as HYPERLINK keeps: `set` replaces. The whole-drawing
  listing selects by the hyperlink's extended data (application `PE_URL`, filter code 1001), so it
  is one selection, not one COM call per object; objects inside block definitions are not reached.
- **DWF export** (#179): `autocad_export` with a `.dwf` path, the PDF route (D-04) with
  `DWF6 ePlot.pc3`: plotter set on the layout, `PlotToFile` with the path alone, the page setup put
  back. Still a **Publish** job. Extended rather than a new tool, so "export" stays one tool and the
  plot code one copy. DWFx (another plotter, name not checked) is left out.
- **Geographic location** (`autocad_geo_location` Change, `autocad_get_geo_location` Read, #180):
  .NET `GeoLocationData` in the plug-in (`set_geo_location`, `geo_location`), checked by reflection
  on the reference DLLs for 2021-2027. Default coordinate system WORLD-MERCATOR (grid, metres), as
  Autodesk's ObjectARX sample uses; `HorizontalUnits` = INSUNITS (refused when 0); scale worked out
  at the reference point, so a metre drawn is a metre on the ground there. Whether the reference
  point wants grid metres or longitude / latitude is not documented anywhere this session could
  read, so the plug-in writes grid first, then lon / lat, and keeps the first that **AutoCAD's own
  `TransformToLonLatAlt`** reads back right: the drawing point at the place asked (1e-6 degrees),
  and a point 100 m along the north asked reading 100 m north on the ground (within 10 %, which also
  catches the units). Neither: refused, nothing changed. The answer names the form that worked
  (`reference_form`), for the live check to settle. **One place:** the sun's LATITUDE / LONGITUDE
  (`autocad_set_sun`, D-86) is the place. Without a latitude and longitude the tool takes it, and
  refuses AutoCAD's San Francisco default; with them, the sun's place is moved to the site in the
  same undo step. The sun's date, time and time zone are never touched. North is degrees clockwise
  from up the screen, as a compass reads.
- **Not proved live.** Rows AQ6-AQ14 in [NEEDS-CHECKING](NEEDS-CHECKING.md), all NOT RUN.

## D-110 - Associative and path arrays are a plug-in operation, checked against Heron's own plan before they are kept

**Decided:** 2026-11-21, part 2 of issue #119, split into #175. **Status:** in force.
`autocad_associative_array` (Change), beside `autocad_array_entities`, which keeps making loose COM
copies. COM has no associative array, so the plug-in's `associative_array` does
`AssocArray.CreateArray(sources, VertexRef, parameters)` with `AssocArrayRectangularParameters`,
`AssocArrayPolarParameters` or `AssocArrayPathParameters` (path as an `EdgeRef` of the curve,
Divide for a count, Measure for a spacing), then `AssocManager.EvaluateTopLevelNetwork` so the items
have their places. Every name and signature was read from Autodesk's reference DLLs (AutoCAD.NET
24, 25, 26), not from memory. What the DLLs do **not** say is what the base point means for a ring
and whether the array's angles are degrees; the choices are: base point = the objects' own point
for a grid and a path, the centre for a ring (radius and start angle from the objects' point);
angles in degrees (ObjectARX's own defaults are 15 between items and 90 between axes). So the
plug-in never trusts them blind: `Bridge/ArrayPlan.cs` works out where each item's base point
should go, and after AutoCAD builds the array its extents must lie inside, and reach across, the
items' boxes (exactly for items that do not turn, within the objects' reach for items that turn).
Anything else aborts the transaction: "AutoCAD built the array somewhere other than asked ...
Nothing was changed." Counts: at most 10,000 items; dividing an open path puts the first and last
items at its ends; measuring fits as many as the path holds, or refuses a count that does not fit
and says how many do. Default base point: one block's insertion point, else the path's start
(path) or the objects' middle. Grids run along the world X and Y (no turned grid yet). ARRAY takes
the originals into the array; the answer lists any left loose. **Answered 2026-12-27:** the first live run refused every array; how AutoCAD really does it is in D-208.

## D-108 - Construction lines, regions, donuts, divide and measure: COM where it has a call, Heron's maths where not

**Decided:** 2026-11-21, part 1 of issue #119 (the smaller ribbon gaps), split into #173, #174,
#177 and #181. **Status:** in force. Four Change tools in a new file, `tools/draw_extra.py`, so the
`autocad_draw_*` tools and the batch are left alone. Not named `autocad_draw_*` for the same reason.
- **Construction line and ray** (`autocad_add_construction_line`, `kind` xline or ray): COM
  `AddXline` / `AddRay`, base point plus a second point. Given an angle, the second point is one
  unit along it. XLINE's own Offset and Bisect options are not built: offset an xline with
  `autocad_offset_entities`, and a bisector is two points the AI can work out.
- **Region** (`autocad_add_region`): COM `AddRegion` on the outlines' own space, one region per
  closed loop. Only lines, arcs, circles, ellipses, splines and polylines are sent; text, blocks and
  the rest are refused before AutoCAD is asked. The outlines **stay** unless `erase_outlines`
  (REGION's DELOBJ is not read: a tool's result should not change with a setting the modeller cannot
  see). With `erase_outlines`, every outline given is erased, and one on a locked layer is refused before anything is made. Holes are cut afterwards with `autocad_solid_boolean` subtract, which already takes regions.
- **Donut** (`autocad_add_donut`): no COM call makes one, so Heron draws the object DONUT makes: a
  closed lightweight polyline of two half-circle arcs (bulge 1 each), constant width
  (outside - inside) / 2, run at radius (outside + inside) / 4. Inside 0 is a filled dot. Many
  centres in one call, as DONUT keeps asking for centres; one undo step. FILLMODE 0 is said, not
  changed.
- **Divide / Measure** (`autocad_divide_curve`): no COM call either. The distances are Heron's maths
  over the run's segments (`acad/geometry.py`, the same reading `autocad_place_along` uses), then
  `AddPoint` or `InsertBlock` at each, in the run's own space. Heron's rules: DIVIDE on an open run
  leaves both ends free (N parts, N - 1 marks); on a closed run the first mark is on its start, so N
  marks. MEASURE starts at the start (or the end, `from_end`), puts no mark exactly on the far end,
  and gives `left_at_end`. A block is turned to the run's own direction (`align`, on by default as
  DIVIDE's "Align block with object? Yes"), not reversed by `from_end`. Lines, polylines, arcs and
  circles only (what `read_path` reads); a sloping line or a run not flat in world plan is refused.
  At most 2,000 marks a call, refused before any position is worked out; a layer name is checked
  before anything is drawn. Splines and ellipses are not built: no tested reading of them as a
  path yet. `autocad_place_along` stays the tool for equal ends.
- **Not checked against Autodesk's reference (D-33).** The help site is blocked from the session
  that built this, and there is no AutoCAD here, so the COM calls (`AddXline`, `AddRay`,
  `AddRegion` and its return, `ConstantWidth`) and the DIVIDE / MEASURE rules above are from
  knowledge. Live rows AP1-AP11 in [NEEDS-CHECKING](NEEDS-CHECKING.md) compare each with AutoCAD's
  own command; all NOT RUN.

## D-105 - A plot style table is not made by Heron: the .NET API cannot write one

**Decided:** 2026-11-21, building issue #68. **Status:** in force (a known limit, [05 §34](05-known-limits.md)).
A plot style table (`.ctb` colour-dependent, `.stb` named) is not part of the drawing: it is a
file in AutoCAD's Plot Styles folder, made in the Plot Style Manager. Autodesk's .NET reference
assemblies for 2021 and 2027 were searched for a way to make or edit one, and there is none: only
`PlotStyleDescriptor` and `PlotStyleNameType` (a plot style's id on an object), the picker
dialog `PlotStyleDialog`, and an event when a layout's table changes. COM has none either. So
`autocad_create_styles` takes no plot style option and says so in its `Don't use when:`; the
modeller makes or copies the `.stb` / `.ctb` in AutoCAD, and `autocad_page_setup(plot_style_table=...)`
sets it on a sheet. **Rejected:** writing the file format ourselves (it is Autodesk's, compressed
and undocumented; a file AutoCAD cannot read would show up only at plot time, and nothing here could
check it), and typing STYLESMANAGER (it opens a window the chat cannot drive).

## D-104 - Multileader and table styles are made by the plug-in; the rules are in the Bridge

**Decided:** 2026-11-21, building issue #68. **Status:** in force; extends D-28 and D-40 (built
and tested offline; live rows AN1-AN12 NOT RUN).
- **Two new plug-in operations**, `multileader_style` and `table_style` (level Change), because
  COM has no call to make either (until now they came in only with `autocad_import_from_drawing`).
  `autocad_create_styles` takes `multileader_styles` and `table_styles` beside its text and
  dimension styles, and stays a Change tool written from a fixed list (D-28): the options are a
  list in `tools/settings.py`, a misspelt one is refused before anything is written, and a test
  holds that list to the options the plug-in reads.
- **The rules are pure code in `Heron.AutoCAD.Bridge/StylePlans.cs`** with their own tests: the
  option words, the defaults and every refusal. The add-in (`DrawingStyles.cs`) only copies a plan
  onto AutoCAD's `MLeaderStyle` / `TableStyle` and reads back what the style then holds. One
  transaction per style: a style AutoCAD refuses is that style's row and nothing of it is kept;
  the others are still made. Text styles come first in the same call (and the same undo mark), so a
  style can use one made with it.
- **A multileader style is Ajmal's TLD label unless asked otherwise (D-24):** MTEXT content,
  straight leaders, the text attached *underline bottom line* on both sides (the leader ends under
  the text), arrow and dogleg (the dialog's "landing") as big as the text, as `autocad_add_label`
  draws them. Sizes are given as they plot and the style's own scale makes them drawing sizes, as
  the Multileader Style dialog does. The dialog's one landing switch is `EnableDogleg` and
  `EnableLanding` together. Arrows are AutoCAD's own by name (`dot`, `architectural_tick`...);
  a block the drawing lacks is made the way AutoCAD's dialogs make it, by naming it in DIMBLK, which
  is put back straight after (the one piece that is not undone if a later step fails, so everything
  else is checked first). An annotative style keeps its own scale (the annotation session's work is
  not touched).
- **A table style keeps text in the vertical middle of every cell (D-83):** title, header and
  data rows take left, centre or right only; top or bottom is refused. A table style has no scale
  of its own, so text heights and margins are given as they plot and multiplied by the scale
  (2.5 at 1:50 is 125). Margins default to a third of the text height, as in AutoCAD's own Standard
  style (0.06 for 0.18 text); header and title heights to the data height.
- **A scale reads as the dimension style's does:** a number is the factor (50 = 1:50), and text the
  way the sheet writes it ('1:50', '2:1'). A bare number below 1 is refused rather than guessed
  (0.02 could be the 1:50 ratio or a factor fifty times too small), the mirror of D-36.
- **Not yet known (live rows):** whether AutoCAD's dialog shows these as set (the attachment
  numbers and the landing switch are from Autodesk's reference, not a run), whether the DIMBLK
  round trip leaves no style override, and whether one Ctrl+Z takes back text styles and plug-in
  styles together. **Rejected:** typing MLEADERSTYLE / TABLESTYLE (each opens a dialog, which typed input
  cannot drive), a COM dictionary `AddObject` of these classes (not proven anywhere), and a general "set any
  property" request (D-40's reason).

## D-102 - A full-sheet preview says what it covered, and can add close-ups

**Decided:** 2026-11-21, for issue #41. **Status:** in force; extends D-04 (the plot route) and
leaves the default preview one picture, as before.
On 2026-10-28 `autocad_preview(area='extents')` of an A1 schematic at 1:1 showed only the two frame
rectangles, while windows over its parts showed everything. The cause could not be seen from here
(no AutoCAD). The two found in the code and in Autodesk's behaviour:
- **Too few pixels for the sheet (most likely).** AutoCAD's PNG plotter has fixed sizes; the
  preview takes the one nearest `width_px` (1600 by default), and the chat app may shrink the
  picture again. Which sizes AutoCAD 2027 offers is not yet known here (row AM5). A whole A1
  (841 mm) fitted into 1600 pixels is about 0.5 mm a pixel: 2.5 mm text and thin lines turn to
  specks while the heavy frame still shows. A window over one part gets the same pixels for less
  paper, which is why windows showed everything.
- **Extents bigger than the sheet.** EXTMIN/EXTMAX grow as things are drawn and shrink only on a
  ZOOM All / Extents, and they count objects on layers that are off, not plotted or on Defpoints.
  A stray or erased object far off makes the sheet small in the picture.

What the code does now: an extents preview regenerates first (as `autocad_get_extents` does) and
the answer says the area plotted (`plotted`), the picture's `pixels` and the smallest text height
that reads (`smallest_clear_text`, 8 pixels a letter), with a `tip` when the drawing's TEXTSIZE is
smaller. **`detail=2` (or 3)** adds 4 (or 9) overlapping close-ups of the same area, plotted as
windows, because windows are the route that showed everything live; each is named (top left ...)
with its corners. Not done: a bigger PNG (the pc3's pixel sizes cannot be changed over COM; a
custom size is a pc3 edit by hand), and plotting the overview as a window (the extents read back
could be staler than AutoCAD's own Extents plot). Close-ups are refused for `area='view'` (no
corners) and skipped, with the reason, in a 3D view or a rotated UCS, where the plan box does not
match the picture. Live rows AM1-AM6 NOT RUN; issue #41 stays open until AM1 says which cause it was.

## D-100 - A busy refusal goes up as it is from every `except`; a source test keeps it so

**Decided:** 2026-11-21, for issue #36. **Status:** in force. Finishes what D-57 began in
`ensure_layer` and `ensure_linetype`.
After the message filter's 3 s (D-57), AutoCAD's refusal ("Call was rejected by callee") still
reached about 300 `except` blocks in the tools that took it for "not there", "use the default",
"skip it", or wrapped it in a plain `AutocadError`. So a busy AutoCAD gave a false failure ("Could
not ..."), or a quiet wrong answer: a layer reported off, the world UCS used instead of his, "UNDO is
off" offered after Discard, an object called gone after an UNDO.
- **One helper, one line per place:** `raise_if_busy(exc)` in `core/errors.py`, first in each such
  `except` (after any clean-up in it). Up at `_with_retry` the refusal is asked again while nothing
  has been written, or becomes "Outcome unknown" once a write began (D-15). Nothing else in those
  blocks changed, so many sessions could edit the same modules at once.
- **What counts as busy (`is_busy`):** the two refusals (RPC_E_CALL_REJECTED,
  RPC_E_SERVERCALL_RETRYLATER), VBA_E_IGNORE (a modal dialog open), or a COM description that says
  "rejected by callee", "busy" or "retry later". It is narrower than `is_retryable` on purpose:
  pywin32's `AttributeError` for a member it cannot resolve is left out, because asking a line for
  its Radius gives the same error, and the tools rightly read that one as "not there".
  RPC_E_SERVERFAULT is left out too: it says the call itself threw.
- **Left as they are, each named with its reason** in `ALLOWED` in `tests/test_busy_sweep.py`:
  putting things back (variables, page setup, locked layers, table redraw, undo groups), presses of
  Esc on the way to the real error, the waits that deliberately read through a busy AutoCAD
  (D-58), reads after the plug-in made something ("do not make it again"), and code with no COM
  call. Raising there would hide the real answer or skip the rest of the clean-up.
- **The gate:** a busy UNDOCTL read before an Ask-to-Keep job is no longer "UNDO is off": if
  AutoCAD stays busy through the retry, the job is refused in words ("AutoCAD stayed busy ... nothing
  was changed") before anything is sent, instead of a bare tool error.
- **The source test:** `tests/test_busy_sweep.py` reads every module in `acad/` and `tools/` and
  the three core modules that call COM. An `except` that can catch a COM error (bare,
  `BaseException`, `Exception`, `com_error`) must call `raise_if_busy` / `is_busy` /
  `is_retryable`, re-raise as it is, or be in `ALLOWED`. One directly in an `async def` is not
  swept: COM runs on the worker thread only, so those reach AutoCAD through `run`, whose retry has
  already answered. New code cannot bring the old way back without the test saying where.
- **What changes for the modeller:** a long busy spell (a dialog left open, a heavy redraw) now
  ends in "AutoCAD stayed busy ... press Esc" or "Outcome unknown, look before retrying", never in
  a made-up failure or a wrong value. Tested offline with fake COM (`tests/test_busy_refusals.py`).
  Not proven in AutoCAD: [NEEDS-CHECKING group AL](NEEDS-CHECKING.md).

## D-99 - One setup program, built with Inno Setup; signing ready behind secrets; tests import their own src

**Decided:** 2026-11-21, for issues #73, #35 and #72 (#72 prepared only). **Status:** in force;
extends D-56. Live rows AK1-AK11 NOT RUN.

**The setup (#73).** `tools/make_installer.py` packs the release folder `make_release.py` leaves in
`dist/` into `HeronAutoCAD-<version>-setup.exe`, with `tools/installer/HeronAutoCAD.iss`.
**Inno Setup, not WiX:** a per-user install is Inno's ordinary case (`PrivilegesRequired=lowest`),
uninstall and update by a fixed AppId are built in, the whole installer is one readable script,
and its Pascal code can refuse while AutoCAD runs and run `Install.ps1`. A per-user MSI in WiX
needs a registry key path for every component and custom actions to run PowerShell, for no gain
here. Inno Setup's licence allows commercial use; its authors ask commercial users to buy a
licence, which a free plug-in does not need. The compiler is **pinned**: 6.7.3 from NuGet
(`Tools.InnoSetup`, which packs the official files), checked in `release.yml` by its SHA-256 and by
the Authenticode signature of its authors (Pyrsys B.V.) on `ISCC.exe`. windows-latest has no Inno
Setup. Inno Setup 7 exists; moving to it is a change of its own.

What the setup does, and why it matches `Install.bat` (D-56):
- **Same places:** the bundle in `%APPDATA%\Autodesk\ApplicationPlugins`, the server in
  `%LOCALAPPDATA%\Heron\autocad`; no folder page. Its AppId is the bundle's UpgradeCode. The
  versions come from `Directory.Build.props` (plug-in and setup) and `autocad_mcp/__init__.py`
  (server) through `/D`; the script refuses to build without them.
- **Refuses** while `acad.exe` runs, or `autocad-mcp.exe` runs from the install folder (a
  developer's `.venv` server elsewhere does not count): at start, again just before copying, and
  when removing. It never closes a program itself (`CloseApplications=no`).
- **Claude** is set up by `Install.ps1 -Connect` and taken out by `Install.ps1 -Disconnect`, the
  same `Connect-Claude` / `Disconnect-Claude` lines `Install.bat` and `Uninstall.bat` run, so the
  two ways can never drift. The last page shows what was set up.
- **Update** is a newer setup over the old one (or over a zip install). It replaces the whole old
  bundle, as `Install.bat` does: just before copying it moves the installed one aside
  (`HeronAutoCAD.bundle.heron-old`, beside it), drops it once the new one is in, and puts it back if
  the install is cut off (cancelled, or a file that would not copy). **Going back** is the older
  setup from the releases page: the setup keeps no `previous` copy. It refuses `/DIR=`, since Claude
  is told the server is in `%LOCALAPPDATA%\Heron\autocad`. **Uninstall** removes only what it installed, plus the `previous`
  copy `Install.bat` kept; saved commands, check lists, logs and the audit stay.
- **The zip and `Install.bat` stay** until Group AK has a live PASS. `Uninstall.bat` now also removes
  the kept earlier version, and sends a setup install to Windows Settings > Apps.

**Signing (#72), prepared, then not bought.** `tools/signing.py` signs Heron's own files with `signtool`
(SHA-256, time-stamped): `Heron.*.dll` in every Contents folder before they are packed,
`autocad-mcp.exe`, `Install.ps1`, and the setup with its uninstaller (Inno's `SignTool`). It runs
only when the repository has **both** secrets `HERON_SIGN_PFX_BASE64` and `HERON_SIGN_PFX_PASSWORD`;
without them the release says *Not signed* (a notice and the run summary) and goes on; one without
the other stops the build. The password never reaches a log. A run started by hand signs a second build with a throwaway test
certificate and checks every signature (`signing-dry-run`, nothing published). **Ajmal decided on
2026-11-21 not to buy a certificate** (#164; #72 closed as not planned): Heron stays unsigned, the
step stays skipped, and a modeller trusts the plug-in once, at its first AutoCAD load (rows AK10,
AK11), and clicks past SmartScreen once. Should that change: since June 2023 public code-signing
certificates come on a token or as cloud signing, so the seller's own step would be added to
`release.yml`; the `.pfx` route also serves a test certificate on a PC of one's own.

**Tests import their own src (#35).** `pyproject.toml` gives pytest `pythonpath = ["src"]`, so a
worktree sharing the main checkout's `.venv` tests its own code, and `tests/conftest.py`'s
`script_env()` puts the same `src` first for scripts a test starts. `tests/test_checkout_import.py`
fails when `autocad_mcp` comes from anywhere else, even with another copy first on `PYTHONPATH`.
`PYTHONPATH=src` in the Linux gate commands is now harmless, not needed.

## D-98 - The plug-in reports drawing events as they happen; a batch goes through it in pieces up to 1,500 characters

**Decided:** 2026-11-21, issues #48 and #45. **Status:** in force (built and tested offline; live
rows AJ1-AJ10 NOT RUN).

- **Drawing events (#48).** The plug-in records AutoCAD's document events as they happen
  (`DrawingEvents`, fed by `DrawingWatch` in the add-in): a drawing *opened*
  (`DocumentCreated`), *came to the front* (`DocumentBecameCurrent`; the one already in front is
  not news), *saved* (`Database.SaveComplete`, read after the command so a Save As gives the old
  name; the automatic save `.sv$` and backups are left out) and *closed*
  (`DocumentToBeDestroyed`). Each event has a number, and the log an epoch that is new for every
  AutoCAD session; 200 are kept. A stdio server has no way in from the plug-in (D-68), so the server
  asks: the new op `drawings {since}` answers the events after that number, read only, on the
  pipe thread.
- **The wrong-drawing guard (D-19) uses them.** `autocad_status` (and `autocad_create_drawing`)
  notes where the log stands; a later change asks for the events since. The checked drawing
  **closed** since (even when the same name is open again: it is a new copy in memory, perhaps
  changed on disk) or **another AutoCAD session** (restarted, or another AutoCAD) is refused with
  "call autocad_status first". A **Save As** of the checked drawing is followed: the same drawing,
  the same units, so no new check. A switch away and back is the same drawing and goes ahead, as
  before. When the plug-in cannot tell (an older one, history dropped off) the guard is exactly
  the name compare it was.
- **Mid-job.** `send_quiet` refuses drawing input once another drawing came to the front (or the
  job's drawing closed) after the job's `begin`, counted only from events AutoCAD reported, so a
  missed event never refuses; the add-in checks the drawing in front again on the main thread
  before typing. That refusal ends the input: the server never types it over COM instead.
- **The palette** redraws its Activity list on every drawing event: a line "In front: plan.dwg",
  the drawing events between the jobs (15 newest), and *not in front* on a job in another drawing.
- **Fewer `Command:` prompts (#45).** Every top-level expression typed leaves one prompt, echo off
  or not. The plug-in's ping now says `quietLimit` (1,500), and `send_quiet` refuses a longer line
  before typing anything. The server builds the batch in pieces up to that (never above
  `QUIET_CHUNK_LIMIT` = 1,500), packs the short set-up pieces into one `(progn ...)`, and keeps
  the last piece (close the undo group, write DONE) on its own, so an error before it never
  leaves the undo group open. Offline, the 41-object batch of the live checks goes from 25 pieces
  to 9. Over COM, from an older plug-in, or when the plug-in refuses, the pieces stay under 600
  (D-21). 1,500 is below the 2,000 characters that worked all day over COM and far from the
  3,000 that arrived as nothing (known limits §3); it is not measured through `SendStringToExecute`
  yet (AJ6, AJ7).
- **Two safety nets found on the way.** A `send_quiet` that went out and got no answer is treated
  as typed: sending it again over COM could draw the batch twice. A batch whose output file has
  DONE but fewer result lines than operations says `missing` with a hint, never a quiet success.
- **After an independent review (same day).** The guard also refuses a drawing *opened* since the
  check when it is the one in front (a Save As, then the old file opened again; a second copy).
  History that dropped off is no longer a reason to ignore the events still there; 200 are kept,
  and every change the guard lets through moves its mark up. Names are compared exactly, so an
  unsaved `Drawing1.dwg` is never taken for `D:\F\Drawing1.dwg`. `autocad_status` takes its mark
  before its work. `send_quiet` now waits (up to 10 s) for AutoCAD to get to the input and answers
  the truth: typed, refused because another drawing is in front (also when the switch came between
  the server's look and `begin`), or not started in time (abandoned, never typed later). A Save As
  of the job's drawing is followed. The add-in keeps the old names by AutoCAD's database, not the
  .NET object, and says a Save As made while closing before the close.
- **Not done:** the Companion page (D-71) is a file the gate rewrites after each job, so it cannot
  update live without a server of its own; the docked palette is the live list.
- **Added after the merge (#165, same day).** `begin` answers `drawingSeq`, where the drawing log
  stood. Between its steps `autocad_sequence` asks the events since (`gate.front_changed_in_job`)
  and stops when another drawing came to the front or the job's drawing closed (a Save As of it is
  the same drawing), like HERONSTOP: the steps before stay, the rest are not run. An older
  plug-in says no number, and the sequence runs on as before.

## D-97 - Arcs are cut in Python; a multiline's Close and control-point splines go through the plug-in

**Decided:** 2026-11-21. **Status:** in force. Issues #52, #55, #56.

**Breaking a polyline with arcs at a block** (`autocad_break_at_blocks`) is plain arithmetic, not
the plug-in's curve splitting. Where an arc crosses the four sides of the block's box is a circle
meeting four lines; each piece keeps the arc's centre and radius by taking the bulge of its own
sweep, tan(sweep / 4), with the arc's sign. Doing it in `acad/geometry.py` means every cut is tested
without AutoCAD (the pieces are rebuilt from their bulges and measured against the arc they came
from), where a .NET `GetSplitCurves` could only be proven live. A closed polyline cut once now comes
out as one open run instead of two pieces meeting at its first vertex - straight ones too.

**MLINE's own Close** has no Automation call: COM's `AddMLine` can only repeat the first point, which
overlaps the last corner. .NET has `Mline.IsClosed`, so `autocad_draw_multiline(closed=true)` draws
the multiline open over COM and asks the plug-in (`close_multiline`) to close it, which mitres the
last corner like the rest. The multiline is drawn by then, so that call never raises (only a busy
AutoCAD goes up, as "Outcome unknown", D-100): if the
plug-in is not in the job or cannot close it, the first point is added again (the old way) and the
answer says `"mitred": false` and why. Drawing it twice to get round an error would be worse.

**A spline by control points** (SPLINE's CV method) has no COM call either (`AddSpline` takes fit
points only), so the plug-in makes it (`add_cv_spline`) with `new Spline(degree, ..., control
points, knots, ...)`. The knots are worked out in Python, where they are tested by evaluating the
curve: clamped for an open spline, so it starts on its first point and ends on its last; for a
closed one the first `degree` points are repeated at the end with even knots all the way, so it
meets itself with no corner. The plug-in checks the same rules again (`SplineCheck`, tested in C#).
That a wrapped, unclamped spline is what AutoCAD shows as closed is the live row AI11's question.

**Editing a spline's fit points** (`autocad_edit_spline`) is done by the plug-in too, because .NET
documents its three calls (`SetFitPointAt`, `InsertFitPointAt`, `RemoveFitPointAt`, 0-based) and COM's
`AddFitPoint` does not say which side of the index it adds. The server reads the points, plans the
edits as steps and works out the points that must be there after; the plug-in runs the steps, reads
the points back and refuses anything else, so a wrong guess about an index changes nothing (its
transaction is aborted). The edits are the drafter's own - move point 2, insert a point as number 3,
remove point 4 - numbered as `autocad_get_entity` now lists them. Fit data cannot be set in one go
(`FitData` has no setter for its points), which is why it is steps.

## D-96 - Every draw and modify tool takes coords='ucs'; a flipped UCS is a mirror; the batch fills

**Decided:** 2026-11-21. **Status:** in force. Issues #50, #51. Extends D-27 and D-30.

**`coords="ucs"` on the single-entity tools.** D-27 kept world coordinates as the contract and gave
`coords="ucs"` to the batch only. Every `autocad_draw_*` tool, text, mtext, dimensions and blocks,
and move, copy, rotate, scale, mirror and array take it now, through the same transform and the
same `ucs_for` (world unless asked; a tilted UCS refused). What each converts is the part that was
missing in D-27: a rectangle's four corners (square to the UCS is not square to the world), a
polyline's vertices and its height (a UCS moved up gives the Elevation), an ellipse's axis, every
angle, a displacement (turned, not moved), a turn (the same amount on any plan UCS). "Horizontal" in
a dimension means the UCS's own X. ARRAY's rectangular rows follow the world's axes over COM, so on
a turned UCS the grid is made copy by copy, each offset worked out in Python. World stays the default,
and a call without `coords` does exactly what it did.

**A flipped UCS is a mirror.** A UCS with its Z pointing down is not tilted, so it passed `ucs_for`,
but anticlockwise in it is clockwise in the world: the batch turned its angles the wrong way. Now
`Ucs.angle_to_world`, `angle_from_world`, `turn_to_world`, `arc_to_world` and `bulge_to_world` say
it once - angles run the other way, an arc's ends swap, a bulge changes sign - and every tool uses
them, `autocad_convert_points` included. Text, mtext, dimensions (and dimension runs), multileaders,
tables, blocks, xrefs and super hatches are **refused** on a flipped UCS: COM puts them on the world
plane, so they would read mirrored in that view, where AutoCAD's own commands put them on the UCS's
plane. Refused, not guessed, as D-27 does for a tilted one.

**Fills, mtext and dimensions in the batch.** D-30 put bulges and text justification into the batch;
hatch, mtext and dimension were left. Now: an **mtext** with its attachment point (long text sent in
the 250-character pieces DXF holds); a **hatch** that is a SOLID fill of its own outline (arcs and
holes included, not associative - a batch operation has no boundary object to follow); and a
**linear dimension** (aligned, horizontal, vertical, rotated) whose line runs through the text point,
in the current dimension style, given the drawing's current DIMSCALE as its own override (0
included, as DIMLINEAR would) - the same reason `autocad_add_dimension` gives it one. Drawn with
`coords="ucs"` on a turned UCS it also carries that UCS as its text direction (DXF group 51,
minus the UCS's angle, as DIMLINEAR writes it), so text kept horizontal reads along the UCS. A text
or mtext with no rotation given turns with the UCS too: left out means 0, which is the UCS's X. The fill is solid only because entmake cannot read a pattern's
lines from acad.pat; patterns, and radial, diametric and angular dimensions, stay with their own
tools (ROADMAP). The geometry - where a dimension line goes, how a loop is written - is plain
arithmetic tested without AutoCAD.

**Filled symbols are opt-in.** `section_mark`, `north_arrow`, `scale_bar` and `level_mark` take
`filled=true`; the default stays the outline until live row AI4 shows an entmade hatch lands, so a
shape that works today cannot start failing on a fill nobody asked for.

## D-95 - Sections, flat views, surfaces, meshes and the new super hatch tiles are plug-in operations

**Decided:** 2026-11-21, for issues #54, #109, #58 and #57. **Status:** in force; extends D-40 and
D-33. None of FLATSHOT, SOLPROF, SECTIONPLANE, PLANESURF, SURFNETWORK, MESH or Express Tools'
image / xref / wipeout SUPERHATCH has an ActiveX call, so each is a listed plug-in operation
(`flat_views`, `section_plane`, `loft_surface`, `planar_surface`, `network_surface`, `add_mesh`,
and `super_hatch` with a `tile_kind`), Change level, one transaction each. Every .NET call was
checked against the AutoCAD 2027 reference assemblies before it was written (the signatures, by
reflection; the plug-in compiles for all three builds).

**One mechanism for a section and a flat view.** Both use AutoCAD's own section object (`Section`)
and `GenerateSectionGeometry`, the call behind "Generate Section / Elevation". A section plane goes
through the modeller's points and is kept; a flat view puts a temporary plane outside the solids'
box on the viewer's side, so it cuts nothing and the 2D "background" it returns is the view with
hidden lines removed, as FLATSHOT draws it. The plane is made with its viewing direction given
explicitly (`Section(points, vertical, viewing)`), so which side is seen is Heron's choice, not
AutoCAD's default. Where each view looks, the third / first angle layout, and where a plane through
two or three points runs (two points: a vertical cut looking left of the line; three: the plane,
a level one looking down with north up) are pure arithmetic in `Bridge/SectionMath.cs`, tested
offline. The 2D lines are laid flat by what they are found to lie on (the plane, already flat, or
neither and then projected), and the answer says which (`laid_flat_from`), because the reference
does not say where GenerateSectionGeometry puts a 2D section's lines; rows AH3 and AH6 settle it.

**What is left out, on purpose.** Hidden (obscured) lines in a flat view: the API gives visible and
hidden lines in one list with no way to tell them apart, so a view shows visible lines only, as
FLATSHOT does by default. Several solids are flattened each on its own unless `join=true`, which
flattens one temporary union of copies: it hides what is behind a part, and loses the line where
two flush faces meet; the modeller chooses. Jogged section lines (more than one segment): later.

**Super hatch tiles.** An image or a wipeout is first made into a small tile block of its own; an
xref is the tile as it is, attached from its `.dwg` if it is not already there. Then the one block
tiling path of D-40 does the rest, so every kind is one object, clipped as XCLIP clips. An xref
this call attached is detached again if the hatch is then refused, because attaching is not only
a database change. Image tiles are capped at 2,000 (raster images are heavy), blocks at 10,000. A
block hatch sends exactly what it sent before, so an older plug-in still does it.

Rejected: typing FLATSHOT (a dialog) or SOLPROF (works only inside a layout viewport and asks
questions); projecting the solid's Brep edges ourselves (no hidden-line removal and no silhouette
lines on a pipe or a cylinder); one "make a surface" operation taking any arguments (each kind is
listed and checked on its own, as D-40 asks).

## D-94 - A 3D shape is pieces in their own frames, made where COM has no doubt and then moved

**Decided:** 2026-11-21, for issue #53. **Status:** in force; extends D-30.
`autocad_make_shape` takes two 3D shapes, `duct_run` and `pipe_spool`. A solid cannot go down the
batch engine, so a 3D shape is generated as a list of **pieces** (straight, bend, flange), each in
its own frame where AutoCAD makes it without any doubt - a box or a cylinder standing on the origin
up +Z, or a profile at the origin revolved round an axis through (radius, 0, 0) along +Y - plus one
4 x 4 matrix that puts it in place. The pieces and their matrices are pure Python
(`acad/shapes3d.py`), so what matters is tested without AutoCAD: each piece ends where the next
begins, each bend leaves the way the next straight runs and is tangent to both legs at
radius x tan(angle / 2), the straights are the legs less the tangent lengths (a spool's cut
lengths), a rectangular duct is carried round its bends without twisting, and every matrix is a
move, never a mirror.

The COM side (`tools/_solid_pieces.py`) uses only calls already in use (AddBox, AddCylinder,
AddRegion, AddRevolvedSolid, Boolean) plus TransformBy with the matrix. Two of its steps check
themselves, because neither convention is in Autodesk's reference: a bend that came out sweeping
backwards (the revolve's sense) is made again the other way, and every piece's box is compared
with the box it should fill, so a piece that landed anywhere else is reported (`verified: false`)
rather than looking finished. A refusal half way takes out every piece already made.

Defaults, said in the tool so nobody is misled: a rectangular bend's centreline radius is the
duct's size in the plane it bends in (R/W = 1), a round duct's 1.5 x D, a spool's elbow 1.5 x the
outside diameter (a long-radius elbow is 1.5 x the nominal size: give `bend_radius` from the
catalogue when it matters). Flanges have no default size; a flange table is the modeller's.
Pieces are separate solids, as they are fabricated, with `join=true` to union them.

Rejected: one sweep along a filleted path (AutoCAD sweeps along a 2D polyline with arcs or a
spline, not a 3D route with bends, and the result could not be checked piece by piece); Rotate3D
and Move instead of TransformBy (two more sign conventions to trust, each failing silently).

## D-93 - The office check lists live in a folder the modeller names; sharing them is its own Publish tool

**Decided:** 2026-11-21, issue #135 (from the brief for this wave: "a folder the modeller names,
e.g. a shared drive, as the office list's home, with the local copy as the fallback, never
overwriting a teammate's file silently"). **Status:** in force. Extends [D-64](#d-64---check-lists-no-data-office-lists-with-project-changes-pass-is-not-complies).

- **Where it is set.** `autocad_checklist(action='office_folder', folder='S:\CAD\Heron')`, once per
  PC, kept in `%LOCALAPPDATA%\Heron\autocad\checklist-office-folder.json`; `folder=''` clears it.
  Not an environment variable in `.mcp.json`: the modeller sets it from the chat, and Heron checks
  the folder answers before keeping it.
- **Reading.** A run takes the list from the office folder first. Each read keeps a copy on this PC
  (`checklists\office-copies\`). When the folder cannot be reached (it is given 10 s, then believed
  unreachable for a minute, so a folder check does not wait per drawing), or its file cannot be
  read, the run says so plainly and uses that copy, naming the date it was read. With no copy, it
  uses this PC's own list of that name, saying so; but if the office folder **has** the list and it
  cannot be read, nothing is run: Heron never runs another list in place of the office's. Saving
  on this PC under a name the office folder has is refused (it would never be used).
- **A project's changes with the project.** `<the drawing's folder>\Heron check list changes.json`
  holds them for everyone who opens a drawing from that folder; it wins over a PC's own changes
  (D-64's store, still used when there is no such file), and a run says when they differ. A file
  there that cannot be read stops the run. Still only severity, target and on/off.
- **Writing is `autocad_share_checklist`, at Publish** (as D-65): it writes outside Heron's own
  folder, where the team reads. A file there that holds something different is replaced only with
  `replace=true`, and the refusal names who saved it (the Windows user), when, and what differs;
  when replaced, what was there is kept in the same file as `previous` (one step back, never
  nested). The file is written beside itself and swapped in only if nobody changed it since it was
  read. **Who may change the office list** is the folder's own Windows permissions: a read-only
  folder is refused, saying so; Heron adds no roles of its own.
- **Every run names its files:** `lists.office` / `office_from`, `lists.project_file` /
  `project_from`, and `file` on every result line.

If Ajmal wants it otherwise (an `.mcp.json` setting for IT to deploy, or roles inside Heron), that
is a new decision; this one is easy to reverse, as nothing else reads the setting.

**Later the same day (an independent review):** a copy is used only if it was read from the office
folder set now (a copy from a folder set before is another office's list), and the warning names
the file it came from; `autocad_check_folder` keeps every run's warning on its line and names the
list it ran (`list`, `warning`); project changes are not shared while the office list cannot be
read (they would be checked against a stand-in and stop every teammate's run); the office and
project folder reads run off the server's main thread.

## D-92 - DXF / DWG files are read with AutoCAD closed (ezdxf, the ODA converter); standards compare with a reference drawing

**Decided:** 2026-11-21, issues #71 and #69. **Status:** in force.

- **`autocad_read_file`** (Read): the summary (DXF version, units, extents, counts, the most
  placed blocks, layouts, xrefs), the layers with objects per layer, the blocks with how many are
  placed and inside other blocks and their attribute tags, every text and mtext, every block's
  attribute values (JSON or CSV), and the text styles, dimension styles and linetypes, of a file on
  disk. It touches no AutoCAD, so the gate lets it through without the plug-in
  (`NO_AUTOCAD_TOOLS`, as `autocad_why`, D-67), audited like every call; `autocad_why` no longer
  says "press Heron" for it. The file is never written; what is read is what was last saved.
- **DXF with `ezdxf`**, now a dependency of the server: every PC installs it once, by name, with
  Claude closed (`.venv\Scripts\python.exe -m pip install ezdxf`,
  [05 §1](05-known-limits.md#1-reinstalling-while-the-server-runs)); without it the tool says how,
  and every other tool works as before. A damaged DXF is read in ezdxf's recover mode and the answer says
  so. Files over 250 MB are refused.
- **DWG, DWS and DWT through the ODA File Converter, only when it is installed.** Heron finds it
  (`HERON_ODA_CONVERTER`, else the newest `Program Files\ODA\ODAFileConverter*`, else PATH) and
  never downloads it. It converts a copy in a temporary folder to an R2018 DXF, with no window and
  a 3-minute limit, then reads that. Without it, a DWG is refused saying it needs AutoCAD, the ODA
  converter, or a DXF of it.
- **`autocad_check_standards(reference=...)`** compares the open drawing with a `.dws`, `.dwt`,
  `.dwg` or `.dxf`: layers by colour, linetype, lineweight and plot; text styles by font, big font,
  height, width and oblique; dimension styles and linetypes **by name only** (COM cannot read a
  dimension style's settings without making it current, which would change the drawing). Each
  name is missing, differs (both values said), or not in the standard (`flag_extra=false` leaves
  those out). Xref and anonymous names are left out; layer 0, Defpoints, Standard and ByLayer are
  never missing or extra. The reference is read by Heron's reader where it can (a DXF always; a
  DWG or DWS when the converter is there), else by AutoCAD's own reader (ObjectDBX, not opened on
  screen, or the open drawing itself); the answer says which in `reference.read_by`. PASS wording
  is D-64's: the checked values are met against that file, never "complies". Pure compare in
  `acad/standard_compare.py`.

Known limits: true colours are compared by their colour number; a `.dws` read by ObjectDBX and the
converter on a real DWG are not proven live (Group AG).

**Later the same day (an independent review):** a reference read in recover mode, or one holding
nothing beyond what every drawing has, never gives `passed: true` (it is `null`, with
`reference.warning`); a table AutoCAD cannot read (layers, styles, linetypes) stops the check,
naming it, instead of counting as empty; the converter gets the copy under a plain name of Heron's
own (it reads that argument as a wildcard filter); header extents at the origin are used.

## D-91 - One PDF from many drawings: the list is made in the server, each drawing is checked by the plug-in, and one problem stops the set

**Decided:** 2026-11-21, for issue #67. **Status:** in force; extends D-41 (the multi-sheet PDF of
the open drawing).
`autocad_publish_pdf` takes `folder` (with `recursive`) or `drawings` as well as the open drawing.
- **The list** is made in Python (`acad/publish_files.py`, tested offline): only `.dwg` files, each
  once (paths compared without case, as Windows does), a folder sorted the way a drafter numbers
  sheets (M-2 before M-10), a list kept in the order given. A file that is not there or not a .dwg is
  refused by name, never quietly left out of the set. At most 300 drawings.
- **Unsaved changes** are checked over COM before the plug-in is asked: a drawing of the set open in
  AutoCAD whose `Saved` is false is refused, because the publisher reads the saved file. The plug-in
  checks DBMOD again for the active drawing.
- **Xrefs** are checked by the plug-in, which reads each drawing (the open one's database, else the
  file read-only on the side): a loaded xref whose file is not at its saved path, beside the host, or
  on AutoCAD's own search paths refuses the set, naming the drawing and the xref. An unloaded xref is
  the modeller's choice and is left alone. Nested xrefs are checked through the xref that holds them.
- **One problem stops the whole set**, and every problem is said at once (`PublishPlan.ChooseAcross`,
  bridge tests): a PDF set with one sheet missing its background is worse than no PDF, and fixing
  three drawings in one go beats three tries.
- The pages go drawing by drawing, each in tab order; `layouts` picks the same-named sheets from
  every drawing that has them. The level stays Publish (D-41).
- Found in review (2026-11-21): a plug-in from before this would ignore `drawings` and publish the
  open drawing in their place, so the server first asks it for `active_sheet` (added with this): one
  without it is refused before anything is published, and an answer without `pages` is not taken
  for the set. Nested xrefs are followed from the xref's own file, up to four deep. Page titles are
  made unique, so two `M-101.dwg` in different folders do not share one.
Not proven in AutoCAD: all of it ([NEEDS-CHECKING group AF](NEEDS-CHECKING.md), AF12-AF15, AF18).

## D-90 - Sheets and viewports are made by the plug-in in .NET; COM stays the fallback; a drawing list is one call and one undo step

**Decided:** 2026-11-21, for issues #64, #65, #66, #39 and #40. **Status:** in force; extends D-27 and
D-40; known limit 23 is the reason.
`doc.PaperSpace` threw a bare Automation error on a sheet made with `Layouts.Add` (2026-11-09), took
`autocad_status` and `autocad_add_table(space="paper")` down with it on a sheet tab (2026-10-28, row
D33), and every `autocad_create_layout` answered "Outcome unknown: AutoCAD went busy" although its tab
was made (row D8). So:
- **The plug-in makes the sheet** (`create_layout`, Change): every refusal (name taken, no such
  plotter, sheet size or plot style table, a .ctb in a named-style drawing, copy source missing)
  comes before the layout is made, tried first on a page setup that is not in the drawing, because
  AutoCAD's layout manager is not trusted to take a layout back when a transaction aborts; should the
  page setup still fail, the layout is deleted once the transaction is aborted;
  the page setup is written through `PlotSettingsValidator` in the same transaction; `copy_from`
  copies the layout **with everything on it** (`CopyLayout`), which COM's `CopyFrom` never did (it
  copies the page setup only). The sheet is put on screen only after the commit, and with
  LAYOUTCREATEVIEWPORT off while it first opens, so AutoCAD adds no default viewport of its own:
  Heron cuts its viewports at a real scale.
- **The plug-in makes the viewport** (`add_viewport`, Change) in the layout's own block, from numbers
  the server works out as before (paper place, look-at point, twist, scale): the view centre is the
  look-at point turned by the twist (`SheetMath.ViewCentre`, bridge tests), the scale is
  `CustomScale`, then it is turned on and locked. No zoom, no model space through the viewport.
  The paper it reports is in the layout's paper units and the way round it plots (AutoCAD keeps it
  in millimetres and the media's own orientation).
- **The twist is the view twist** (VIEWTWIST): the picture turns anticlockwise by it, by the same
  rule as the view centre. So `align_to_ucs` on a UCS turned 23 degrees now gives 337 (-23), what
  PLAN leaves on that UCS; before, it gave +23, which by that rule turns the plan 46 degrees off.
  Found in review and reasoned from AutoCAD's display-coordinate rule, not measured: AF6 (and D15).
- **Clip** (`clip_outline` corners, checked here: closed, not crossing itself, with area; or
  `clip_handle`, a closed shape already on that sheet) sets the viewport's non-rectangular clip, as
  VPCLIP does, and the viewport takes the box round the outline as its place. Plug-in only: with an
  older plug-in a clip is refused and nothing is made, rather than a rectangular viewport passed off
  as clipped.
- **Annotation scale** defaults to `match`: the viewport's own scale, added to the drawing's list if
  missing (last, after every refusal, as D-81 does), so annotative text inside it shows at its size.
  Over COM it is tried with CANNOSCALE while in the viewport.
- **COM stays the fallback** for a plug-in without these operations (older, or `--no-bridge`); the
  answer's `made_by` says which made it. Over COM a busy AutoCAD after the layout is added is now
  answered from the drawing read back: the sheet is made, check its page setup (#40), or "Outcome
  unknown" naming the tab to look for.
- **Title blocks** go into `layout.Block`, never `doc.PaperSpace`, and no tab is switched for them;
  `get_space(doc, "paper")` falls back to the active layout's block; `autocad_status` reads each fact
  on its own and names the ones AutoCAD would not give in `unreadable` instead of failing whole, with
  the active sheet's count from its block, else from the plug-in (`active_sheet`, Read) (#39).
- **`autocad_sheet_set`** (#66, Change) makes a drawing list (number, title, scale, view) into
  layouts, viewports and filled title blocks. The whole list is checked first and every problem said
  at once; the run is one undo mark (the plug-in's steps run inside it), so one Ctrl+Z or Discard takes
  the set back. A sheet AutoCAD refuses part-way stops the run and the answer lists what was made,
  rather than undoing by itself; a sheet whose layout was made but whose viewport or title block was
  refused is listed too, as unfinished, so a retry is never told its name is taken. Not built on `autocad_sequence`: the sequence keeps one undo step per
  step (D-29), and a sheet's title block needs its viewport's fitted scale.
Not proven in AutoCAD: all of it ([NEEDS-CHECKING group AF](NEEDS-CHECKING.md), AF1-AF11, AF17). Whether the
plug-in's transactions land in the server's one undo mark is AF9.

## D-87 - Lights are listed and switched by the plug-in; the sun, default lighting and exposure are variables

**Decided:** 2026-11-21, for issues #62 and #63. **Status:** in force; extends D-42, whose "never
change DEFAULTLIGHTING behind the modeller's back" stands: only `autocad_switch_lights` changes it,
when asked in words. **None of these tools renders** (Ajmal's rule): they set lights, sun and
exposure, and Ajmal presses Render. `autocad_render` (Admin, types `-render`) was still on main as
the one exception when this was written; it was removed the same day (#158, the last bullet below).
- **List** (`autocad_list_lights`, plug-in `list_lights`, Read), like the Lights in Model palette:
  every light in model space, then in each block definition (not layouts, not xrefs), with handle,
  name, kind, on or off, intensity and its unit, Kelvin, layer, position, and for a light in a block
  the block's name and its number of inserts. The same answer gives the sun (on, date, time, place,
  and azimuth and altitude as AutoCAD gives them, their unit still to be checked), DEFAULTLIGHTING,
  LIGHTINGUNITS and the exposure, and says why a render may come out dark.
- **Switch** (`autocad_switch_lights`, plug-in `switch_lights`, Change): a light by handle, else
  every light of that name (a light inside a block definition repeats in each block), or all of
  them. One name not found refuses the whole switch and lists the names there are, so nothing is
  half done. A light in a block definition switches in every insert, which is what a light block is
  for. The sun (SUNSTATUS) and default lighting (DEFAULTLIGHTING) are plain variables written over
  COM, default lighting first, so the sun goes on in a viewport that already shows user lighting.
  If AutoCAD still asks its viewport lighting question, the dialog watch (D-66) closes it and names
  it; that is a live row.
- **Exposure** (#62, `autocad_set_render_exposure`, Change): the LOGEXP... variables belonged to
  the old renderer and are gone in 2027. The current renderer's Exposure (EV, -6 to 21, lower is
  brighter) and White balance (1000-20000 K) are documented as the variables EXPVALUE and
  EXPWHITEBALANCE (Autodesk help 2016-2023), so the tool writes those over COM, in the type each
  already holds, and reads them back. If this AutoCAD does not answer for one, nothing changes and
  the answer names the Render Environment & Exposure palette (RENDEREXPOSURE): known limit 22. The
  .NET API also has a per-viewport `PhotographicExposureParameters` (Exposure, WhitePoint), and the
  palette's own data class holds the current viewport's tone settings: that is the route to try if
  the variables turn out gone (ROADMAP), not built now, as which of the two the renderer reads is not
  proven.
- **Added 2026-11-21, `autocad_render` removed (#158):** Ajmal asked the parent session to decide
  ("What is the best thing you can decide that one"), and it decided to remove the tool. His rule is
  that Heron never runs the render; `-render` waits on prompts and can stall AutoCAD, and a scripted
  render has been reported to drop objects; an Admin-only exception would still let a chat hang
  AutoCAD with the Admin padlock on. So the tool, its level and its preset and size tables are gone
  (one tool fewer), and Heron has no tool that renders: it sets the camera, sun, lights and exposure,
  and the modeller presses Render. `autocad_preview` stays for a picture to look at. Live row F22 is
  marked removed; F23 proves the sequence ceiling with `autocad_run_lisp` instead. This supersedes
  D-33's "`autocad_render` drives that".
Not proven in AutoCAD: all of it ([NEEDS-CHECKING group AE](NEEDS-CHECKING.md)).

## D-86 - A camera view is a saved view with perspective and a lens; the sun's date is set on the viewport's sun; the visual style is read back

**Decided:** 2026-11-21, for issues #59, #60 and #61. **Status:** in force; extends D-42 and
replaces D-35's "the style cannot be read back" (D-35's typed VSCURRENT stands).
- **Camera view** (`autocad_add_camera_view`, plug-in `add_camera_view`, Change): one view record
  written through the .NET API with perspective on, the lens set, the target, and the direction from
  the target to the eye (the API's own meaning of ViewDirection), saved under a name and, unless
  told not to, put on screen with `SetCurrentView` (and warned about when the viewport is in 2D
  Wireframe, which draws no perspective). A layout's view of the same name is never replaced. The
  view's width and height are the lens's field at the target, so lens and size agree. The field is
  worked out across a 36 mm frame, as AutoCAD
  calls its lens a 35 mm camera's (50 mm: 39.6 degrees, 24 mm: 73.7 degrees); whether AutoCAD's own
  Field of view reads the same is a live row. No camera glyph is drawn, so CAMERADISPLAY does not
  matter. Rejected: DVIEW (it hangs), `entmake` of a VIEW record (it came back at 50 mm, 2026-11-09),
  typing CAMERA (it worked by hand, but its prompts differ between releases), and `-VIEW` (it keeps
  only what is on screen; `autocad_save_view(from_screen=true)` stays for that).
- **Sun date and time** (`autocad_set_sun`, plug-in `set_sun`, Change): AutoCAD has no variable for
  them; they live on the current model viewport's sun (DXF 91 = Julian day, 92 = ms after midnight).
  The .NET `Sun.DateTime` takes the calendar date and clock time, so the plug-in writes that, only
  the parts given, and makes the sun when the viewport has none. The sun hangs off the viewport
  record, which AutoCAD does not keep up to date as the view moves, so for this one operation the
  plug-in writes the live viewports into the drawing first and gives them back after. The place is
  three plain variables over COM: LATITUDE, LONGITUDE and TIMEZONE, the last as hours x 1000 plus
  minutes from a UTC offset (Qatar 3000, India 5030; read back, a last digit naming one place of
  several, as in 3001 or 9031, keeps its offset). A year outside 1900-2200 is refused before
  anything is written. The answer reads it all back, with the 91 and 92 values Heron expects, so a
  live check can compare them with `(entget)`. Model tab only.
- **Visual style read back** (#59): `autocad_set_3d_view` types VSCURRENT as before, then asks the
  plug-in (`current_view`, a Read operation, allowed inside its View job) which style the viewport
  has: the live view's, else the viewport record's, by its name in the drawing's visual style list.
  A different style from the one asked for is said in `visual_style_warning`, not counted as a
  failure: the record can be behind the screen (an independent review of PR #152), and
  `autocad_preview` is the proof. Without the plug-in the field is null with the reason, and the
  tool still works.
Not proven in AutoCAD: all of it ([NEEDS-CHECKING group AE](NEEDS-CHECKING.md)).

## D-85 - eTransmit is packed by Heron, into one folder, from what AutoCAD itself finds

**Decided:** 2026-11-21, building issue #114. **Status:** in force.
AutoCAD's transmittal COM library (AcETransmit) needs registering and was never tried here, so
`autocad_etransmit` packs the drawing itself. The plug-in lists what the drawing needs (a Read
operation, `list_dependencies`): images, PDF / DWF / DGN underlays and font files of the drawing and
of each loaded xref, and each layout's plot style, every file found with AutoCAD's own search
(`HostApplicationServices.FindFile`: the saved path, the drawing's folder, the support path). Xrefs,
nested too, come from the xref tree the server already reads (D-41's `autocad_xref_tree`). The
server then puts every file in **one folder** (or one zip) beside the drawing and writes a
`transmittal report.txt` of what was packed and what was missing. The saved paths are not
rewritten: AutoCAD finds an xref, image or font by its bare name in the drawing's own folder, as
eTransmit's "Put all files in one folder" relies on. Two different files with one name: the second
is listed as a clash, never renamed silently. Plot styles go in `PlotStyles`. The drawing is packed
as last saved, so a drawing with unsaved changes is refused; nothing is ever written over (a second
pack gets " (2)"). It writes files, so it needs the Publish padlock. Missing files are listed, never
guessed.

## D-84 - Overkill is worked out in Python; boundary, underlays and clips by the plug-in

**Decided:** 2026-11-21, building issues #112, #104 and #118. **Status:** in force; keeps D-03 and
D-50.
- **Overkill** (`autocad_overkill`) reads lines, arcs, circles and polylines over COM and works out
  in plain Python (`acad/overkill.py`, tested offline) what is a copy, what lies inside or overlaps
  on one line or one circle, and what lies on a polyline. The tolerance never adds up from one
  piece to the next: everything erased or merged lies within it of the kept line (or circle), and
  the kept one is only stretched along itself (found in review: a pair-by-pair check could turn a
  curve of short lines into one straight line). The first call lists it by handle with a `plan_id`;
  only `confirm=true` with that `plan_id` erases and stretches, so the confirm does exactly what was
  listed or nothing, in one undo step, and then the plug-in's erase question asks the modeller
  (D-50), as for every erase. The oldest object (lowest handle) is the one kept. A
  polyline is never broken or changed: Heron cannot do that in one safe step, so overlaps on
  polylines are listed, not fixed. Typing OVERKILL was not used: its dialog and prompts cannot be
  shown as a list first.
- **Boundary** (`autocad_trace_boundary`) is the plug-in's `Editor.TraceBoundary`. -BOUNDARY or
  BPOLY typed through AutoLISP or a command is **never** used: on a big plan it hung AutoCAD for
  over 100 s (Ajmal's note). The trace is kept small: with a window AutoCAD zooms there first, the
  objects crossing it are counted (over `most_objects`, 5,000 by default, it is refused untraced),
  and the view is put back after. The server waits at most `timeout` seconds (60 by default) for
  the answer, through a shorter wait on the plug-in call; a trace already running cannot be cut
  short, which the answer says.
- **Underlays and clips:** a raster image is attached and clipped over COM (`AddRaster`,
  `ClipBoundary`); a PDF / DWF / DGN underlay is attached, and an xref, block or underlay clipped,
  by the plug-in, which COM has no call for. An xref clip is XCLIP's spatial filter with the world
  outline taken into the block's own coordinates; an underlay clip is taken into the underlay's.
  Every outline is checked first (`acad/clip.py`): closed, at least three corners, an area, not
  crossing itself, arcs in short steps (1/10,000 of its size).

## D-83 - Excel ranges as linked tables, table cells by address, and copying between open drawings

**Decided:** 2026-11-21, building issues #117 and #106 (ribbon audit, #94). **Status:** in force;
adds to D-40, D-62, D-63 and D-75, which stand.
- **A real Data Link, made by the plug-in.** `autocad_table_from_excel` reads the sheet with
  `acad/xlsx.py` (D-69) first, so the range, the size and the cells Excel only *shows* as a date, a
  time or a percent are known before anything is made. Then the plug-in operation `excel_table`
  adds a `DataLink` (adapter `AcExcel`, connection string `file!sheet!range`, `SkipFormat`) to the
  drawing's Data Link Manager and sets it on a new table with `Cell.SetDataLink`, in one
  transaction. COM has no data-link call; the .NET names were read from Autodesk's reference
  packages for 2021 to 2027 and build without a warning, but have never run in AutoCAD (D-33).
- **When a link cannot be made, the table is filled, and says so.** A `.csv`, `link=false`, no
  plug-in to ask (`--no-bridge`), an older plug-in, or AutoCAD failing to make or read the link
  gives a table filled over COM with the sheet as it is now, `"linked": false` and
  `not_linked_because`. Nothing else falls back: HERONSTOP, a padlock turned off mid-job, or a
  refusal the modeller has to act on (no sheet tab for `space='paper'`, no such table style) stops
  the job, and "Outcome unknown" is never followed by a second table: the first may be there. A cell Excel only shows as a date, a time or a percent is left
  empty in a filled table and listed in `excel_converted` (the D-75 rule), never written as the
  number behind it. A linked table shows the range exactly: no title row is added to it.
- **`autocad_update_table_links`** (plug-in operation `update_table_links`) updates linked tables
  from their sheets in two steps, as DATALINKUPDATE does: each link reads its workbook again
  (`DataLink.Update`; a link keeps a cached copy), then the table takes the new values
  (`Table.UpdateDataLink`, `SkipFormat`). All of them or those named, in one transaction: one that
  cannot be read stops the job and nothing is changed. A table that is not linked is listed.
- **Cells by address.** `autocad_set_table_cells` counts rows and columns from 1 at the table's
  top-left cell, title and header rows included, the way an Excel address does ("B3" = row 3,
  column 2). Only cells whose text really changes are written (a change of case is a change),
  old -> new in `before_after` (D-62). A cell linked to Excel, content-locked, or inside a merged
  cell is listed and left alone. A cell past the end is refused unless `grow=true`.
- **Heron's tables keep their text in the vertical middle of each cell**, keeping the style's
  left / centre / right: per row type on a new table (`autocad_add_table` too, `SetAlignment`),
  per cell on a written cell, every cell on a linked one. Never worth failing a table for.
- **No empty title row.** A new table starts with a merged title row and a header row; with no
  title (or no headings) asked for, the tool sets `TitleSuppressed` (`HeaderSuppressed`) so the
  rows below are not written into one merged cell. Done in `autocad_add_table` too, which before
  wrote its headings into row 0 when there was no title (expected to fail on all but the first
  cell; not seen live, since every live table had a title). These are AutoCAD's older table flags: whether
  they still turn those rows into ordinary rows on today's tables is live row AC13.
- **The copy lands in the drawing Heron checked.** `autocad_copy_from_drawing` copies from
  another open drawing *into the active one*: the gate's wrong-drawing guard, its UNDO mark, Keep or
  Discard and the plug-in's change count all belong to the active drawing, so the change must be
  there. The source is only read; neither drawing is switched by the tool. COM `CopyObjects` with
  the target's space as owner brings the layers, linetypes, styles and blocks the target lacks; a
  name the target has is the target's own (listed in `already_here`). One `CopyObjects` per owner
  (model space, each layout), then a move from the base point. Previews (`dry_run`) write nothing.

## D-82 - Attribute definitions in make_block; ATTSYNC by the plug-in, values kept by tag

**Decided:** 2026-11-21, building issue #115 (ribbon audit, #94). **Status:** in force; adds to
D-25 rule 2 and D-40, which stand.
- **`autocad_make_block(attributes=[...])`** adds attribute definitions with COM
  `AcadBlock.AddAttribute` (height, mode, prompt, point, tag, value). Checked first, the way ATTDEF
  checks: a tag has no space or `!` and is stored in capitals; a tag only once; a constant
  attribute needs a default; constant and preset together are refused (pick one). Flags are
  AutoCAD's AcAttributeMode numbers: invisible 1, constant 2, preset 8. Positions are drawing
  coordinates, like the objects; one left out is stacked under the base point, 1.5 text heights
  apart; the height defaults to TEXTSIZE.
- **ATTSYNC is a plug-in operation** (`sync_attributes`), because COM cannot add an attribute to
  an insert already placed. The server plans it (`acad/block_attributes.py`, offline) and the
  plug-in does it in one transaction, by the same rule: a value already typed is **kept, matched
  by tag** (a tag that appears twice is matched in order); a tag the definition gained comes in
  with its default; a tag it lost, or made constant, goes. A kept attribute goes back to the
  definition's place, height and style (`SetAttributeFromBlock`), except one holding a field or a
  multi-line one, which is left exactly as it was so nothing typed is lost. The attributes kept stay
  where they are in the insert's list and the new ones follow, in the definition's order: Heron
  does not reorder them, and the server's plan says it the same way (a different order alone
  changes no tag).
- **Which inserts:** every insert of the block by its real name in model space and on every sheet
  (a dynamic block's `*U` copies included), or the handles given. An insert on a locked layer is
  left out and listed. Inserts inside other blocks' definitions are reached with `nested=true`
  ([#156](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/156), added the same day): every ordinary block definition is read for them (layouts are
  already covered, xrefs are another drawing's, `*U` copies are AutoCAD's own); off by default
  because it reads every definition and changes every copy of the block that holds them.
- `add_attributes` adds new definitions to an existing block first (positions from its base point,
  as the block is drawn; one with no position is stacked under the lowest attribute the block
  already has, so it never lands on one), then syncs, in the same transaction. The inserts are
  found in the shared scratch selection set: a named set of its own would cost an undo step. A `dry_run` writes nothing and says
  what each insert keeps, gains and loses.

## D-81 - Layer states and annotation scales go through the plug-in; isolate and merge are COM

**Decided:** 2026-11-21, building issues #107 and #108. **Status:** in force.
- **Layer states** (`autocad_layer_states`; listed by `autocad_list_layers`) are saved, restored
  and deleted by the plug-in with .NET's `LayerStateManager` (`layer_state`, `layer_state_names`).
  The issue said COM; COM's manager is reached only through a ProgID with AutoCAD's version in it
  and has no call that lists the states, and its calls could not be checked here, while the .NET
  calls (`SaveLayerState`, `RestoreLayerState`, `GetLayerStateNames`, the `LayerStateMasks`
  numbers) were read out of Autodesk's own reference assemblies for 2021 and 2027 (D-33).
- **Isolate** (`autocad_isolate_layers`) turns the other layers off, frozen or locked over COM,
  after saving the layers as they were as the layer state `HERON-ISOLATE` (on, frozen, locked, and
  the current layer in its description). The kept layers are turned on and thawed first, then one
  is made current if the current layer would be hidden, then the rest are hidden: AutoCAD will not
  make a frozen layer current, nor freeze the current one. Isolating again keeps that first state;
  `unisolate` restores it, puts the current layer back and deletes it; a refused restore puts the
  current layer back as it was, and a plug-in that cannot read the states is said, not taken for
  "nothing isolated". `autocad_layer_states` will not restore
  or save over that name, so the two cannot get mixed up.
- **Merge** (`autocad_merge_layers`) needs `confirm=true`. It moves objects on the old layers in
  model space and every layout (one selection per layer, the name escaped so `-`, `#`, `.` are not
  wildcards, then matched exactly), inside block definitions (not xrefs) and in block attributes.
  An old layer is deleted only when nothing failed to move off it, and is relocked if it is kept.
  Layer 0 and xref layers are refused, as old layers and as the target; the target must already
  exist.
- **Annotative** (`autocad_annotation_scales`, `autocad_list_annotation_scales`, and
  `annotative=true` on `add_text`, `add_mtext`, `add_dimension`, `dimension_run`,
  `add_multileader`): the plug-in uses `DBObject.Annotative`, `AddContext`, `RemoveContext`,
  `HasContext` and the `ACDB_ANNOTATIONSCALES` collection (`annotation_scales`,
  `set_annotation_scales`), all in the reference assemblies. A scale is found by name, else by its
  paper : drawing ratio; a missing 1:N is added to the drawing only when asked, and only after every
  check has passed (the scales to remove are found first, then each object is checked to keep one),
  so a refusal never leaves a new scale in the list. An annotative object keeps at least one scale
  (a removal leaving none is refused, nothing changed). Made annotative
  with no scale given, an object gets the current one. Heights stay in drawing units at the current
  scale, and the reply gives the paper height, so a wrong assumption shows at once (live row AB9).
- **A drawing tool's annotative step never fails the call** once the object is drawn: what did not
  happen comes back as a warning, so the chat does not draw it twice. A dimension that did not become
  annotative is given the drawing's DIMSCALE after all (or keeps its `dim_style`'s scale), so it is
  never left at plain style size. Without the plug-in the tool
  refuses before drawing anything. The object is drawn over COM and made annotative by the plug-in
  inside the same undo mark (live row AB10 proves the one Ctrl+Z).

## D-80 - A dimension run takes a named style per dimension; spacing is Heron's maths, the break is typed

**Decided:** 2026-11-21, building issues #37 and #116. **Status:** in force.
- **`dim_style` on `autocad_dimension_run` (#37).** The name is checked against the drawing's
  dimension styles before anything is drawn (an unknown one is refused, naming those it has), set as
  `StyleName` on each dimension, and the drawing's DIMSCALE is then **not** written over it: the
  style's own scale wins (`scale_to_write`). The style is never made current, because putting the old
  one back afterwards wipes the DIMSCALE override `autocad_drawing_setup` left on it. A dimension
  that will not take the style is deleted and listed in `failed`, not left at the wrong size (and if
  it cannot be deleted either, `failed` says it is still there). An
  annotative run is not given DIMSCALE either. The scale the first dimension took from the style
  comes back as `style_scale`, for live row AB1.
- **Dimension space (#116).** COM has no definition points on a rotated dimension, so it cannot move
  the dimension line without moving the extension line origins. The plug-in reads each dimension's
  direction and line point (`dimension_lines`, Read) and sets `DimLinePoint`
  (`move_dimension_lines`, Change); where each goes is `plan_spacing`, tested offline. The base stays
  put; every other parallel dimension keeps its side and its order out from the base and goes to
  1, 2, 3 ... spacings; 0 lines them up; one not parallel is skipped and named, and so is one whose
  normal is not +Z (its Rotation would be measured from world -X).
- **Dimension break (#116).** Neither COM nor .NET has a call for a break, so DIMBREAK is typed:
  Multiple, each dimension as `(handent "...")` (the handle checked as hex first, so nothing else
  reaches the command line), then Break or Remove. Anything not a dimension, in the other space, or
  on a locked or frozen layer is refused before anything is typed: DIMBREAK drops what it cannot
  pick, and with none left the typed `_B` would start BLOCK at the prompt. A prompt still open is
  cancelled and said. The breaks are not
  read back: the reply says to look with `autocad_preview`.

## D-79 - Explode, draw order, match properties, groups: plain COM, checked first

**Decided:** 2026-11-21, building issues #105, #111 and #110 from the ribbon audit (#94).
**Status:** in force; nothing here is proven in AutoCAD yet (NEEDS-CHECKING group AA).
- **Explode** (`autocad_explode`) calls the object's own `Explode` and returns the new handles.
  Autodesk's reference says it replaces the object, but forum reports say the original can stay;
  so Heron looks for the original afterwards and erases it if it is still there. The erase goes
  through D-50's question. A block with attributes is skipped unless `allow_attribute_loss=true`:
  exploded, an attribute shows its tag, not its value, so the values are listed in the answer.
  MINSERT arrays are refused. Exploding a part breaks drafting rule 2, so the tool says so.
- **Draw order** (`autocad_draw_order`) writes the space's own `ACAD_SORTENTS` table through its
  extension dictionary (`GetObject`, else `AddObject(..., "AcDbSortentsTable")`), with
  `MoveToTop` / `MoveToBottom` / `MoveAbove` / `MoveBelow`, as DRAWORDER does. All the objects (and the
  reference) must be in one space.
- **Match properties** (`autocad_match_properties`) copies named properties: the general six
  (layer, colour, linetype, linetype scale, lineweight, transparency) by default, `text_style` and
  `dim_style` on request or with `all`. Only what differs is written, before / after is listed
  (D-62), and a property the target does not have is skipped and said. A true colour is copied as a
  true colour. **Lineweight and transparency** also go on `autocad_modify_entity`: lineweight in
  millimetres as AutoCAD lists them, or hundredths (5 and up), or ByLayer / ByBlock / Default; a
  value AutoCAD does not have is refused. Transparency 0-90 (AutoCAD's own limit) or ByLayer /
  ByBlock, written to `EntityTransparency`.
- **Groups**: `autocad_list_groups` (Read) and `autocad_group` (Change: make, add, remove, ungroup)
  over the drawing's `Groups` collection. Names follow AutoCAD's symbol rules; a name taken is
  refused (use add); a missing name gets GROUP1, GROUP2 ... Ungroup deletes the group object only;
  Heron then checks every member is still there and says so if not.
- **Added the same day, from the review:** match properties and `autocad_modify_entity` write the
  layer last (moved first onto a locked layer, an object refuses its other properties; the answer
  still lists the layer first); a group whose objects cannot be added is not left behind empty.

## D-78 - Trim, extend, fillet, chamfer, break, join and stretch are worked out in Python

**Decided:** 2026-11-21, building issues #103 and #49. **Status:** in force; nothing here is proven
in AutoCAD yet (NEEDS-CHECKING group AA).
- **The geometry is Heron's own** (`acad/edit2d.py`, plain functions tested without AutoCAD, as
  the shape library is, D-30), not a typed TRIM or FILLET. A typed command waits for picks, and a
  command left waiting blocks everything after it (known limit 21). The tools read each object,
  ask the geometry for the new shape, and write it back by setting the object's own points:
  `StartPoint` / `EndPoint`, `StartAngle` / `EndAngle`, a polyline's `Coordinates` and bulges. Extra
  pieces are `Copy()` of the object, so layer, colour, linetype, extended data and the handle of the
  first piece stay. No plug-in change was needed.
- **In plan, on flat objects.** Everything is worked in world X and Y, as TRIM does with PROJMODE at
  its default. A sloping line, an arc or polyline on a tilted or flipped plane, and a polyline whose
  width changes along it are refused rather than flattened or stripped. One constant width is kept.
- **The rules a draftsman expects.** Trim removes the part pointed at, out to the next edge or to
  the end; edges count as drawn, not as if they ran on (EDGEMODE 0); edges are read once, before
  anything changes. Extend runs a straight end along its line and an arc end round its circle, to
  the nearest boundary ahead, both ends when no point is given. A closed polyline cut twice opens
  there; a circle cut or broken becomes an arc (a new object, so the circle's erase is asked about,
  D-50). Fillet and chamfer work on two lines (each keeps its end farther from the corner, or the
  side of `keep_points`; the new arc or line takes the first line's look; radius 0 is a sharp
  corner) or on one polyline's corners (it stays one polyline: bulges, D-30 rule 17). A corner next
  to an arc, or on a segment too short, is skipped and said. Join makes one line, one arc or one
  polyline, keeping the first object given where it can; a branch or a gap is refused with where.
- **Shape changes for #49**: `autocad_edit_vertex` (move, add, remove a polyline vertex; move a
  line's end) keeps the bulges, as a grip drag does; `autocad_stretch` moves the points inside a
  window, moves a circle, text, block or point whole when its base point is inside, and moves
  anything else only when it is wholly inside, listing the rest. No `Lengthen` yet ([#154](https://github.com/Ajmalpshaik/Heron-AutoCAD/issues/154)).
- **Safety:** an object on a locked layer is refused before anything is written, a failed write
  takes back the copies it made, the same object twice is refused, and a call with nothing to do
  opens no undo step (D-62). Each call is one undo step.
- **Added the same day, from an independent review of PR #153:** the copies are written before the
  object itself, so a copy that refuses leaves the object whole; an object's handle is read before
  it is written or erased; a fillet's new arc (or a chamfer's line) is made first and taken away if
  the lines refuse; join keeps a polyline it was given rather than making a new one; one rule for
  "straight" (a bulge under 1e-9, as `geometry.segments` has it) everywhere.

## D-77 - Quiet answers, and a busy answer names the command AutoCAD is in

**Decided:** 2026-11-21, from issues #44 and #47 (rows D8, D33). **Status:** in force; adds to
D-41, D-57 and D-62, which stand.
- **`quiet=true`** on `autocad_sequence`, `autocad_batch_draw`, `autocad_dimension_run` and
  `autocad_add_centre_marks` answers with counts and handles only (`core/quiet.py`). Numbers, words,
  `handle`, `handles` and every `..._handles` list (`new_handles` of a copy or an array) stay; the first 5 of what failed stay; every other list of objects goes and
  `left_out` says how many there were. Its handles are kept as `handles` when the answer had none,
  but never mixed into a `handles` already there (centre marks: the marks, not the circles). An object
  the call created keeps `{"created": true, "handle"}`, so Keep or Discard still finds what to take
  back. In a quiet sequence each step's answer is made quiet; a text answer is cut at 300 characters,
  an error never. Off by default, so every answer reads as before.
- **The plug-in's ping says `command`**: the command its tracker (D-41) sees the active drawing in,
  or null. It is read on the pipe thread, so it answers while AutoCAD is busy. An older plug-in
  leaves it out, and the server then says nothing about the command.
- **The gate asks only when a call ended on a busy AutoCAD**: `connection.busy_count()` goes up when
  the retry loop gives up on a busy AutoCAD (Outcome unknown, or "stayed busy") and when
  `autocad_run_lisp` never got to read its answer. Then the plain line names where AutoCAD is ("it is
  still in the HATCH command", "evaluating AutoLISP", "in no command now, so a redraw or a box held
  it") and what the plug-in counted so far ("after 2 added..." or "counted no drawing object ... so
  far"). Busy before anything was taken is REFUSED, "nothing was changed". A read gets one sentence
  in its answer instead, since a read has no plain line. The busy wording is used only when the
  answer itself says AutoCAD was busy: a sequence whose one step was turned away while the others
  drew is still DONE, "some parts failed".
- **An answer that never heard how the job ended is not DONE.** `autocad_run_lisp` with
  `timed_out: true` now reads OUTCOME UNKNOWN with the count so far; before, its line said DONE.
- **Left out:** a plug-in version bump (the parent session does it) and naming the command in the
  plug-in operations' own "Outcome unknown" (they already say it when AutoCAD never started them).
  Live rows Z5-Z9 NOT RUN.

## D-76 - An undo sent as a command is a write; long AutoLISP goes in pieces cut between forms

**Decided:** 2026-11-21, from issues #42 and #46 (known limits 3, 12, 21). **Status:** in force;
closes the gap D-15 named and replaces the 2,000-character refusal of 2026-11-09 for code of
several forms.
- **UNDO, U, REDO, MREDO and OOPS** through `autocad_send_command` are still sent outside an undo
  mark, but the write is marked just before the send. A busy AutoCAD after that is OUTCOME UNKNOWN
  in its own words ("sent twice, it would undo or redo one step more than asked"), never a second
  send. Busy before the send is still asked again: nothing reached AutoCAD. It also counts as a
  write for the gate, so `autocad_undo_last` no longer undoes past a raw UNDO. **The gate's own
  `UNDO _Back`** (Discard, and the end of a dry run) is marked the same way: a second Back would go
  past Heron's mark into the modeller's earlier work.
- **`autocad_run_lisp` cuts long code between its top-level forms** (`acad/lisp_forms.py`), never
  inside one, into pieces of at most 700 characters; several forms in one piece go inside
  `(progn ...)`. The pieces run in order inside **one undo mark**, each with the wrapper of known
  limit 21. A form up to 2,000 characters may stand alone; one longer is refused, with its number
  and how it starts. At most 12,000 characters and 20 pieces a call.
- **A piece that times out, leaves a command open or is refused stops the rest**, and the answer
  says which piece and what ran before it: a command split over two top-level forms is cancelled
  at the end of its piece, so the next piece would act on a half-done command. Stopped after a
  piece ran, the first line is OUTCOME UNKNOWN, never DONE or "nothing was changed".
- **The save, plot and export check reads the code as it is sent** (no comments), so a `"` inside a
  comment can no longer hide a `(command "_.QSAVE")` after it.
- **What is sent is compact**: comments go and spaces close up, outside strings only, so a `;`
  comment can never swallow the closing brackets on the command line, and the length counted is the
  code AutoCAD reads. Brackets and quotes are checked by reading the code, so `(princ "(")` is no
  longer refused. A busy AutoCAD as a piece is sent is now "Outcome unknown", not "check the LISP
  syntax". `USERS1` and `USERS2` are put back even when AutoCAD refuses the expression.
- **Left out:** catching a LISP error at once (`vl-catch-all-apply`) instead of waiting out the
  10 s; the wrapper stays as it was proven. Live rows Z1-Z4 and Z10 NOT RUN.

## D-75 - What a review of the new tools found, and the rules added

**Decided:** 2026-11-21, after an independent review of the code of PRs #124, #143 and #146.
**Status:** in force; adds to D-63, D-69 and D-70, which stand.
- **Excel's own typing is never written (D-69).** A number cell whose format shows it as a date, a
  time, a fraction or a percent (built-in formats 9-22, 27-36, 45-47, 50-58, or a custom format with
  d, m, y, h, s or %, quoted text left out) is read as `xlsx.Converted` and listed in
  `excel_converted`, not written: "1:100" typed in Excel would otherwise become "0.0694".
- **A tag named HANDLE, BLOCK or LAYOUT** gets " (tag)" after its column heading, and only the first
  column of each of those names is Heron's own. A row with values but no handle is listed.
- **A row is used only when its Block matches** the block that has that handle in this drawing; the
  workbook names the drawing it came from ("Exported from" on Read me), and the answer warns when
  it is applied to another one.
- **The folder check closes only what it opened (D-70):** decided by what AutoCAD had open before
  and after, never by the path alone.
- **Dry runs (D-63):** no UNDO mark is put down while AutoCAD is in a command (the mark would be
  typed into that command, and UNDO Back would then go past the job); a dry run that began no write
  and changed nothing counted sends no UNDO Back; a cancelled dry run still goes back to its mark,
  queued after the work on the COM thread.
- A cell reference with no column letter, a row past 50,000 or a column past Excel's last is a
  plain refusal, not a crash or a runaway list. A named button (D-74) goes to the first box with
  that title, so the field says to avoid a title many boxes share.

## D-74 - A command or expression may name one button for one box it expects

**Decided:** 2026-11-21, from Heron AI for Revit (issue #101, follow-up to D-66). **Status:** in
force. `autocad_send_command` and `autocad_run_lisp` take `expect_box` (the box's exact title) and
`press` (the button's text), both or neither. Before anything is sent, the server asks the plug-in
(`expect_dialog`, plug-in **1.7.0**) inside the running job; the plug-in takes it only from an
**Admin** job of this chat (a named button may be Yes or OK), one per job. `DialogWatch` presses
that button only on a box whose title is exactly the one named (ordinal, trimmed), only once, only
while that job runs, and only when the box has that button enabled; every other box still gets
Cancel, else No, else Esc. The note says `asked`, so the chat reads "Heron pressed Yes on it, as
this call asked", not "closed it". A refusal, or an older plug-in, stops the call before the
command is sent. The decision stays in `DialogWatch.cs`, tested offline.

## D-73 - AutoCAD always starts disconnected; no file can make it connect

**Decided:** 2026-11-21 by Ajmal PS, issue #141 (option 2 of three). **Status:** in force. Replaces
the "`autoConnect` stays a file setting" line of D-59.
`"bridge.autoConnect": true` in `heron-autocad.config` made AutoCAD connect to Heron at start without
the modeller's press of **Heron**. Every padlock was still off, so a chat could change nothing, but it
could read the drawing's name, path and contents without a click, and any program that can write
that file (an AI chat too) could switch it on.
- **Removed.** The plug-in no longer connects at start; the key is ignored like the old padlock
  lines. `HeronConfig` has no `AutoConnect` any more (a bridge test checks it stays gone).
- **Not taken:** keeping it with a warning in the docs (option 1), and allowing it only from the
  administrator's policy key (option 3). It was off on the owner's PC, so nothing changes for him;
  an office that wants it can ask for option 3 later.
- **Live row:** R10 (NOT RUN).
## D-72 - The offline gates run on Linux with pywin32 stand-ins; Windows-only tests skip, saying why

**Decided:** 2026-11-21 (issue #102). **Status:** in force. Cloud sessions run on Linux, where
pywin32 does not install, so three of the four gates could only say NOT RUN. `tests/winstubs/`
holds stand-ins (`pythoncom.com_error` and the `VT_*` numbers, a `VARIANT` that keeps its type and
value, `pywintypes.error`, the `ctypes` names `message_filter.py` needs); `tests/conftest.py` and
`tools/check_structure.py` put them on the path **only** when `pythoncom` cannot be found, so on
Windows and in Windows CI nothing changes. They talk to nothing. The tests that need Windows itself
are marked to skip off Windows with the reason: real named pipes (8 in `test_bridge.py`, and the C#
`[WindowsFact]` server test), the COM message filter on a real thread (5), Windows path rules (5),
CRLF in a Windows checkout (1). The stand-ins are test code, never a dependency of the server.
**Later the same day:** `.gitattributes` now gives `tools/release_files/*` CRLF on every checkout, so
a release built on any machine has Windows line endings, and that one test runs everywhere again.

## D-71 - The Companion page is a file per chat, not a server

**Decided:** 2026-11-21, from Heron AI for Revit's companion page (its docs/40, D-108; issue #91).
**Status:** in force. `autocad_companion` (Read) writes one HTML file per chat in
`%LOCALAPPDATA%\Heron\autocad\companion`; after that the gate rewrites it after every job in
that chat (`core/companion.py`, `gate.companion_state()`), and it reloads itself every 5 s. No
port, no listener, no script (a Content-Security-Policy of `default-src 'none'`), every value
escaped, so there is nothing on the PC to reach. The page shows only what the gate already holds
(activity, the drawing last checked, what `autocad_undo_last` could take back) and what
`autocad_companion` read in its own Read job (drawing, units, layout, view, selection, with the
time): no COM outside a job. Writing it never fails a job. Pages older than 7 days are removed.
Revit's editable tables and dashboard need the page to send things back, so a local server with
a token: left for a decision of its own. Design: [15 §3](15-sheets-folders-companion.md).

## D-70 - A folder of drawings is checked read only, one at a time, as a View tool

**Decided:** 2026-11-21, from Heron AI for Revit (its D-181, accepted there, not built; issue
#97). **Status:** in force. `autocad_check_folder` opens each `.dwg` read only, runs the check
list with that drawing's own project changes (`run_list(..., doc_of=...)`, the same code as
`autocad_checklist`), and closes it unsaved; a drawing already open is checked where it is and
left open; the modeller's drawing is made active again at the end. It changes which drawing is
open, never what is in one, so it is a **View** tool (like `autocad_open_drawing`) and needs no
Changes padlock. A drawing that will not open is NOT RUN with AutoCAD's reason; HERONSTOP leaves
the rest out. Not ObjectDBX: a database opened that way has no selection sets or system
variables, which the checks read. Design: [15 §2](15-sheets-folders-companion.md).

## D-69 - Attributes go to Excel and back; only the cells the modeller changed are written

**Decided:** 2026-11-21, from Heron AI for Revit (its D-182, D-183; issue #96). **Status:** in
force. Two tools, because a tool's padlock is a property of the tool (D-65):
`autocad_export_attribute_sheet` (Publish: it writes a new `.xlsx` next to the drawing, never over
one) and `autocad_apply_attribute_sheet` (Change). The workbook has an **Attributes** sheet to edit
and an **As exported** copy, so the compare (`acad/attribute_sheet.py`, offline) tells the
modeller's edit (written) from a change made in the drawing since (kept) and from both (a
conflict, listed, not written). A blank cell never empties an attribute. Only changed cells are
written, in one undo step, listed old -> new (`before_after`, D-62); nothing to write opens no undo
step. A `.csv` with a Handle column is accepted and compared with the drawing alone. The `.xlsx`
is written and read with the standard library (`acad/xlsx.py`): no new package. Design:
[15 §1](15-sheets-folders-companion.md).

## D-68 - One docked Heron palette: Activity with Undo by D-54's rule, saved commands run by a copy of the server

**Decided:** 2026-11-21, from Heron AI for Revit's Activity and Commands panes (issues #92, #93).
**Status:** in force; supersedes the last sentence of D-55 (a command run with no AI is now copied).
`HERONPALETTE` (or Heron > **Heron palette** on the ribbon) opens one `PaletteSet`, docked right,
with two tabs drawn in Heron's window style (D-45: Surface card, top strip, Ink header with the
heron, Ink insets, brand buttons); the palette's own title bar stays AutoCAD's. The rules live in
the bridge, tested offline (`ActivityLog`, `SavedCommandList`, `PaletteServer`); the add-in only
shows them and makes the AutoCAD calls.

- **Activity** lists Heron's change jobs (Change, Admin, Publish) in this AutoCAD, from every chat,
  newest first, 30 kept, with what the plug-in counted (D-50). Reads and views are left out.
  **Select** and **Zoom** take what the job made or changed (up to 500) and work whichever chat
  holds this AutoCAD, but not while a job runs, and only in the job's drawing. The palette's Zoom
  runs with undo recording off, so it leaves no step between the job and its Undo.
- **Undo** belongs to the modeller, like Ctrl+Z: no padlock, no chat, any chat's job. It uses
  D-54's rule, from what the plug-in itself knows: Heron's newest change job in this AutoCAD, a
  Change job that ended `done` and changed something, not itself an undo, in the drawing in front,
  nothing changed outside Heron's jobs since it ended (`JobChanges.ChangedSince`), UNDO on with more
  than one step (UNDOCTL), and with no UNDO mark (Ask to Keep was off at begin) no Heron zoom or show
  since. With the mark it is `UNDO _Back`, else `UNDO 1`, typed into AutoCAD; when UNDO ends,
  Heron checks that what the job made is gone, as `autocad_undo_last` does. Anything else is
  refused with the reason in plain words. A chat's `autocad_undo_last` stays limited to its own job;
  after a palette Undo it is refused, because the drawing changed since.
- **Saved commands** reads the files the server saves (`%LOCALAPPDATA%\Heron\autocad\commands`,
  D-55) every 2 s while the tab is open, so a command saved in a chat shows without a restart;
  search, fill the inputs (each typed value takes its example's type, a blank with a default is
  left to the server), **Run**. Run does not go round the gate and the plug-in does not replay the
  steps itself: it starts a copy of the server for that one run
  (`python -m autocad_mcp --run-saved request.json --acad-pid <this AutoCAD>`), which is a chat of
  its own to the plug-in. It runs `autocad_status` first (units, D-19), then `autocad_saved_command`
  through the same gate, hold, padlocks, Keep or Discard, erase question and HERONSTOP, prints one
  line `{"ok", "message"}`, and releases the hold so the modeller's chat is not kept out for 3
  minutes. While a chat holds this AutoCAD, Run is refused with "in use by another chat", as for any
  second chat. Every server writes `%LOCALAPPDATA%\Heron\autocad\server.json` (its Python) when it
  starts; that is how the palette finds one, so Run needs Heron to have run once on this PC.
- **Not copied:** a separate Commands pane (one palette with two tabs instead), and asking a
  running chat's server to run it (a stdio server has no way in from the plug-in).
- **Added after the merge (same day):** the palette's run never inherits a way round the gate or
  another chat's id from the environment AutoCAD was started with: `HERON_AUTOCAD_BRIDGE` is forced
  on, `HERON_CONVERSATION_ID` and `CLAUDE_CODE_SESSION_ID` are dropped (`PaletteServer.
  PrepareEnvironment`), and the server refuses `--run-saved` with the checks off. A job whose end
  never came stops counting as running after 20 minutes (`ActivityLog.MostJob`). While a palette Undo
  waits for AutoCAD, the plug-in refuses a new job's begin with a plain "try again" (`BlockedBy`,
  at most one minute), so the UNDO never lands inside a chat's job (#138).

## D-67 - Finding and explaining: why a job cannot run, what failed, a question gets a read tool

**Decided:** 2026-11-21, from the comparison with Heron AI for Revit (issues #88, #89, #90, #43).
**Status:** in force. Adds to D-48 and D-49. The ideas are Revit's `heron_why`, `heron_gaps` and
its question mode; the code is this project's own.

- **`autocad_why`** (Read) takes a job in plain words, finds its tool with the same search as
  `autocad://tools/find`, then lists what is in the way, worst first, each with what to do: no
  tool, a read-only server, the plug-in not installed, nothing connected, two AutoCADs and none
  picked, server and plug-in from different releases, a plug-in older than the tool needs (read
  from the tool's own "plug-in X or newer" line, so it cannot drift), a padlock off, an update the
  chat has not loaded. It says what it cannot see from files: an open command, a locked layer,
  another chat holding AutoCAD.
- **`autocad_gaps`** (Read) sums up the last N days (1-90) of the audit log: calls per tool,
  failures grouped by a plain reason with what to do, the slowest jobs. Drawings by file name
  only; reading the log (`autocad_gaps`, `autocad_why`) is not counted.
- **The audit line gets a `reason` word** when a call is refused or fails, from a fixed list in
  `core/audit.py` (`changes_off`, `not_connected`, `autocad_busy`, ...), worked out from the
  message. Only the word is kept, never the message, because a message can name layers, handles or
  folders. Lines written before this read as `other`.
- **Both tools need no AutoCAD.** The gate runs them like `autocad_use_autocad` (D-49): through
  `guarded`, audited, but without looking at AutoCAD first (`gate.NO_AUTOCAD_TOOLS`). They read
  only Heron's own files. Not a way round the gate: they are Read, touch no drawing, and the set
  is named in one place.
- **A plain question never gets a change tool first.** `autocad://tools/find/{phrase}` treats
  "how many...", "what ...", "which...", "is there..." as a question: the matches are only tools
  that read, and anything else that matched is listed apart under `would_change_the_drawing`.
  "does" and "do" are left out on purpose: "does the ductwork clash" is answered by
  `autocad_check_interference`, which makes solids. Measured on `tests/test_find_tool.py`: 84 of
  97 phrases first (80 before) and 97 of 97 in the top three (96), plus 13 new question phrases.
- **The audit folder never becomes relative** (#43): with `%LOCALAPPDATA%` unset, empty or not a
  full path, it is `~/AppData/Local/Heron/autocad/audit`, where Windows normally points it.
  `bridges_dir()` has the same pattern and is left for its own change.

- **Changed the same day by D-59** (the padlocks moved into AutoCAD's memory): `autocad_why`
  can no longer read them, so it names the padlocks a job needs (`needs_changes`, ...) as
  reasons that do not block, says it cannot see whether they are on, and never claims one is
  off. The refusal itself still names the padlock, and `autocad_gaps` counts it. A `dry_run`
  refusal (D-63) is logged with the reason word `no_dry_run`.
- **Changed again the same day (#140):** the plug-in's `ping` now carries its padlocks, so
  `autocad_why` asks the AutoCAD this chat works in and says which are on; only with no answer
  does it fall back to naming them without guessing (D-59, "Added 2026-11-21, after the merge").

Pinned by `tests/test_why_and_gaps.py` and `tests/test_find_tool.py`. Live rows: Group W.

## D-66 - A box AutoCAD opens during a Heron job is closed with Cancel and named

**Decided:** 2026-11-21, from the comparison with Heron AI for Revit (issue #83). **Status:** in
force; NOT RUN live (NEEDS-CHECKING group V). Adds to D-57 and [05 §24](05-known-limits.md#24-a-busy-autocad-turns-calls-away).
A box AutoCAD opens mid-job (a file dialog from a typed command, "Save changes?", an error message)
stalls every later call until the modeller presses Esc. Heron for Revit answers such a popup with
"no" and tells the chat; this is the same idea, written fresh for AutoCAD.
- **How it looks:** a background timer in the add-in, every 250 ms, only while a job runs, reads
  `GetLastActivePopup` of AutoCAD's main window. Chosen over `SetWinEventHook`: a hook needs a
  message loop on its own thread and fires for every object in the process, while a short poll
  during a job is all that is needed and starts and stops with the job. Nothing it calls sends a
  message to AutoCAD's windows (`InternalGetWindowText`, `PostMessage`), so a hung AutoCAD cannot
  hang it.
- **Which window counts** (`Heron.AutoCAD.Bridge/DialogWatch.cs`, tested offline): only while a job
  runs; only a modal box (AutoCAD's main window disabled) that can take input and has stood for
  400 ms; never a window that was open when the job began (that is the modeller's); never a Heron
  window ("Heron - ..." and the banner) and never while Heron's own Keep or Discard or erase
  question is up.
- **What it presses:** Cancel, else No, else Esc (a standard box gets its Cancel command, any
  other its ✕, which WPF, WinForms and MFC all treat as Cancel). **Never OK, never Yes.** One press
  per box; after 5 boxes in one job Heron stops pressing and says so.
- **What the chat is told:** a new op `dialogs {job}`; the server asks it after every job's work
  and adds `heron_dialogs` to the answer: "AutoCAD showed 'X'; Heron closed it with Cancel,
  nothing was kept from that step." A box still open after 2 s is said too, with "close it, read
  the drawing back". An older plug-in answers "unknown op", which means no boxes.
- **Not done:** a box the modeller opens *themselves* while a job runs cannot be told apart and is
  closed too ([05 §25](05-known-limits.md#25-the-dialog-watch-closes-every-new-box-in-a-job)).

## D-65 - A check list run is saved by its own Publish tool, as new files only

**Decided:** 2026-11-21, from Heron AI for Revit's QA reports (its D-178); issue #86. **Status:** in
force. `autocad_checklist_report` runs a list exactly as `autocad_checklist` does and saves the run
next to the drawing as `<drawing> - checklist <list> - <date>.xlsx` and `.html`. It is a separate
tool, at **Publish**, and not a `report` option on `autocad_checklist`: a tool's padlock is a
property of the tool and is never worked out from what the caller passes (`core/risk.py`), so a
"save" option on a Read tool would have written files with the Publish padlock off. Never
overwrite: when either file of the pair is there, the next number is used (` (2)`, ` (3)`, at most
999), and each file is opened in exclusive-create mode, so a file that appears in between is not
replaced either; if the page cannot be written the workbook just made is removed. An unsaved
drawing has no folder and gets no report. The workbook is written with the standard library (an
`.xlsx` is a zip of XML parts): `openpyxl` was not a dependency, and adding a package means every
PC reinstalls ([05 §1](05-known-limits.md#1-reinstalling-while-the-server-runs)) for one sheet of
text. Known limit: one sheet, text and numbers only, no colours in Excel (the HTML page has them).
**Later the same day:** the workbook is now written by `acad/xlsx.py` (D-69's writer), so Heron keeps
one `.xlsx` writer: a Summary sheet and a Check list sheet with its header row frozen; every cell
is text. Still no colours in Excel.

## D-64 - Check lists: NO DATA, office lists with project changes, PASS is not "complies"

**Decided:** 2026-11-21, from Heron AI for Revit's D-165, D-169 and D-179; issues #84, #85, #87.
**Status:** in force. Extends [D-52](#d-52---check-lists-are-the-modellers-sentences-on-a-fixed-catalogue).

- **Four results.** PASS (the checked value is met), FAIL, **NO DATA** (could not decide: what the
  check needs is missing - no such title block, xrefs unreadable, no text to compare, or only part
  of the objects read when nothing wrong was found in that part) and NOT RUN (switched off for this
  project). NO DATA is never counted as a PASS: the verdict is FAIL if anything failed, else NO DATA
  if anything could not be decided, else PASS. Before this, a missing title block was NOT RUN and a
  run capped at `max_entities` could still say PASS. The same holds for title blocks, and for
  `autocad_check_standards`: after a capped read with nothing found, `passed` is `null`, not `true`.
- **Coverage line on every run:** "2 of 4 decided, 1 no data, 1 not run" (decided = PASS + FAIL).
- **Office and project.** The office list is the saved list,
  `%LOCALAPPDATA%\Heron\autocad\checklists\<name>.json`, as in D-52 ('before issue' ships with
  Heron); an office shares one by copying that file to each PC. A project's changes are kept per
  project folder (the folder the drawing is saved in, as for the notes, D-53) in
  `%LOCALAPPDATA%\Heron\autocad\checklists\projects\`, never in the drawing or its folder. A
  change names an office check by its `id` and may set only **severity**, **target** (new values for
  that check's own parameters) and **on**. Adding a check, or changing what one does (its check,
  label, clause, advice, or a parameter it does not have), is refused naming the line: no hidden
  logic in a project. If the office list changes so a project change no longer fits, the run stops
  and says how to set or clear them. Each run names every check it used (`checks_used`) and where
  it came from (office / project), and a changed line says what changed from what.
- **A read that failed is NO DATA too** (later, #211): a dimension whose size or a text whose
  height could not be read makes its check NO DATA unless a failure was found among the rest; the
  block table is read strictly for `xrefs_found`, so a damaged table is NO DATA, never "no xrefs";
  a busy AutoCAD is raised for the retry. `checklists.gather` has its own tests.
- **PASS is not "complies".** PASS means the checked value is met, for what Heron read, against the
  source named on the line (its clause, else the list). `autocad_checklist`,
  `autocad_checklist_report` and `autocad_check_standards` carry the same `pass_means` sentence; no
  answer says a drawing complies; [DISCLAIMER.md](../DISCLAIMER.md) says it in plain words. Heron
  never signs a drawing off.
## D-63 - Any change tool can run as a dry run, inside Heron's UNDO mark

**Decided:** 2026-11-21, from Heron AI for Revit (its D-155). **Status:** in force.
`dry_run=true` on any Change tool runs the job for real inside an UNDO mark (D-18), takes the
plug-in's count, then goes `UNDO _Back` to the mark and checks every object it made is gone, the way
Discard does. The answer is the tool's own answer with `NOTHING CHANGED - a dry run: it would have
made ...` first (D-62); the handles in it no longer exist, and it says so. No Keep or Discard and no
erase question are asked, since nothing is kept; the banner says "Dry run: ...". The gate gives it,
so no tool was edited: `tool_errors` adds the argument to every Change, Publish and Admin tool that
has no `dry_run` of its own, and passes it to the gate, never to the tool. Tools that already had
one keep their meaning: a preview that writes nothing (annotate, convert, dimensions, patterns,
settings, shapes, text tools, sequence, saved commands). Refused before anything is sent: every
Publish and Admin tool (a file written, a command or AutoLISP run cannot be taken back by an UNDO
mark; the argument is there so a dry run is refused, never ignored and run for real), and
`autocad_undo_last`. A dry run needs UNDO on (UNDOCTL), or it is refused and nothing runs. If going
back fails, or a new object is still there, the answer is OUTCOME UNKNOWN, naming them. A dry run
leaves nothing for `autocad_undo_last`, since the undo history moved. A step inside a sequence
cannot be a dry run on its own. Not proven live: that `UNDO _Back` takes back every kind of change
(layers, variables, plug-in operations) as it does objects (rows T4-T5).

## D-62 - Every change answers with one plain line first

**Decided:** 2026-11-21, from Heron AI for Revit (its D-168, and its failure answers).
**Status:** in force. A Change, Admin or Publish job's answer starts with one line: `DONE`,
`NOTHING CHANGED`, `REFUSED` or `OUTCOME UNKNOWN`, a dash, one plain sentence; then a blank line and
the tool's own answer, unchanged. It is added in one place, the gate (`core/answers.py`, called from
`core/gate.py`), so no tool can forget it, and saved-command runs and sequences get it the same way.
The word comes from facts, not from what the tool says it did: the plug-in's count of objects added,
modified and erased (D-50), whether a write began at all, Keep or Discard, and whether Heron's UNDO
mark (D-18) was down. Rules: a padlock or guard refusal is REFUSED (nothing was sent); a tool error
with nothing counted is REFUSED; a tool error after objects changed, or "Outcome unknown", is OUTCOME
UNKNOWN and says whether the UNDO mark is there; a Discard is NOTHING CHANGED; a Change job that
began no write is NOTHING CHANGED. The count is of drawing objects only, so a job that wrote and
counted nothing (a new layer, a variable) is DONE, said carefully, and Admin and Publish jobs are
never NOTHING CHANGED (a save, a command or a variable is not counted). Only with the plug-in on:
with `--no-bridge` there is no count, so there is no line. Reads and views have none. Scripts and
tests that parse answers drop the line with `answers.body()`; steps inside a sequence still see the
tool's own answer, so "Error:" still starts a failed step there.
**Before and after** (from Revit's D-156): `autocad_modify_entity`, `autocad_set_attributes`,
`autocad_find_replace_text`, `autocad_set_dynamic_properties`, `autocad_create_layer`,
`autocad_set_layer_state`, `autocad_set_current_layer`, `autocad_delete_layer`,
`autocad_set_variable` and `autocad_drawing_setup` add `before_after`: one row per value changed,
naming the object (`handle`, or `layer` / `variable`), the `property`, `from` and `to`; the first 50,
then `before_after_more` counts the rest. They read each value first and write only what differs, so
asking for what is already there writes nothing and leaves no undo step; an empty `before_after`
then lets the line say NOTHING CHANGED even for a layer or a variable, which the count cannot see.
**No empty undo step** (issue #80, Revit's D-160): only that part is done. A kept job that changed
nothing is not taken back afterwards, because whether AutoCAD keeps an entry for an empty undo group
or a lone mark is not known; one more `UNDO` would then undo the modeller's own last change. Written
up in [05 §26](05-known-limits.md#26-a-job-that-changed-nothing-may-still-leave-an-undo-step), live
row T7.

## D-61 - A chat reopened after a restart keeps its hold

**Decided:** 2026-11-21, from Heron AI for Revit (its D-188). **Status:** in force.
The plug-in lets one chat at a time into an AutoCAD (the hold). Each server process made a new chat
id, so when the Claude app restarted and reopened the same chat, the new server was a stranger and
its own hold refused it for three minutes. The server now takes its id from, in order:
`HERON_CONVERSATION_ID` (a script or a developer fixes it); then the host's own chat id,
`CLAUDE_CODE_SESSION_ID`, as `sha256("heron-conversation:" + id)`, first 32 hex characters (the
host's id is never sent as it is); then a new random id. The same chat gives the same id; two chats
give two. Only the server itself follows the host (`follow_host_chat()` in `server.main`): a
command-line script such as `tools/live_check.py`, run from a chat's terminal, imports the same
modules but stays its own chat, so it never takes or keeps that chat's hold by accident, and
`tools/protocol_check.py` starts its server without the host's variable. Not proven live: whether
Claude Code passes that variable to MCP servers, and keeps it on a resumed chat (row T1). Without
it, nothing changes: a new id, as before.
## D-60 - A Windows policy can hold a padlock off

**Decided:** 2026-11-21, from issue #77 (the idea of Heron AI for Revit's D-166, layer 3; no files
copied). **Status:** in force.
For an office that installs Heron for many modellers. The plug-in reads
`HKLM\SOFTWARE\Policies\Heron\AutoCAD`, its own key, so an office can set AutoCAD apart from Revit.
DWORD values `AllowChanges`, `AllowPublish`, `AllowAdmin`: **0 holds that padlock off**. The text
"0" counts too, for a value typed as a string by mistake. 1, any other number, no value or no key
leaves the padlock to the modeller.
- **Read fresh on every call**, so a policy pushed while AutoCAD runs applies at once. A padlock it
  holds is also put off in memory: lifting the policy never turns it back on without a click.
- **Shown:** Settings draws the padlock as **HELD**, with "A Windows policy on this PC holds this
  off.", and it cannot be pressed. A chat is told "Changes is held off by a Windows policy on this
  PC ... Only the PC's administrator can lift it." (`Texts.ChangesHeld` and the Publish and Admin
  ones). The refusal stays `refusedBy: "Changes"`, so the server needs no change.
- **A key that cannot be read holds nothing.** Only an administrator can make HKLM unreadable or
  write it, so failing open here gives no program the modeller runs any power. The 64-bit view is
  read, as AutoCAD 2021 and later is 64-bit only.
- **Ask to Keep has no policy.** Not asked for; easy to add the same way.
- **Tested off Windows:** the reading sits behind `IHeronPolicy`; the bridge tests use a fake, and
  the real `WindowsPolicy` is only checked never to throw. Live rows R5-R7 NOT RUN.

## D-59 - The padlocks live in AutoCAD's memory; no file can turn one on

**Decided:** 2026-11-21, from issue #76 (the idea of Heron AI for Revit's D-166; no files copied).
**Status:** in force. Replaces the "saved in a file, read fresh on every call" part of D-16 and
[06](06-heron-plugin.md); the fail-closed rule of D-16 stays for what the file still holds.
The padlocks were saved in `%APPDATA%\Heron\autocad\heron-autocad.config` and read on every call,
so any program that can write a file, an AI chat included, could turn one on without the
modeller's click, skipping "turning a padlock on asks first".
- **In memory only** (`Bridge/HeronPadlocks.cs`). Every AutoCAD starts with Changes, Publish and
  Admin **off**. Nothing is read from or written to a file for them.
- **Ask to Keep starts off, as before** (Ajmal's choice, 2026-11-21), and lives in memory too: no
  file can switch it on or off. A modeller who wants it turns it on in Settings after each AutoCAD
  start.
- **Only the modeller's click moves a switch:** in Settings, or in the same question
  `HERONCHANGES` / `HERONPUBLISH` / `HERONADMIN` open (kept for command-line users; they ask exactly
  as Settings does, and a typed command sent by a program still needs that click). Turning off
  still never asks. The pipe has no request that reaches the padlocks.
- **Each open AutoCAD has its own padlocks.** Before, the file shared them between AutoCADs. Own
  padlocks are the simple answer: what the modeller unlocked is the AutoCAD in front of them.
- **The file keeps** `bridge.autoConnect` and `ui.activityBanner` only. The old padlock lines are
  ignored, never read, and the plug-in no longer writes the file. `autoConnect` stays a file
  setting: it only connects, and with every padlock off a chat can then read but change nothing.
  Since D-73 `autoConnect` is ignored too.
- **`autocad://diagnose`** no longer reads padlocks from the file: it would have reported stale
  lines as on.
- **Added 2026-11-21, after the merge:** `autocad_why` (D-67) still read the padlocks from that
  report, so it said every padlock was off even with Changes on. Now the plug-in's `ping` answer
  carries `padlocks` (changes, publish, admin, askToKeep) and `held` (what a D-60 policy holds),
  read-only; `autocad_why` asks the AutoCAD this chat works in, and a held padlock gets its own
  reason (`admin_held`: ask the PC's administrator) instead of "type HERONADMIN". No answer
  (nothing connected, several and none picked, a plug-in older than 1.6.0) keeps #134's rule: the
  padlocks are named (`needs_changes`...), never guessed, and do not block. Pinned by
  `tests/test_padlocks_from_plugin.py` and the bridge `PadlockTests`.
- **Added 2026-11-21, the guard's two gaps (issue #142):** it now also refuses an Edit or Write of
  a script (`.ps1`, `.bat`, `.cmd`, `.py`, ...) whose content would write either target when run
  later, except in this repository's own `tests/` and `.claude/hooks/`. For `gh` and `git`
  commands it no longer looks inside quoted text (an issue body, a commit message), so mentioning
  the file is not taken for writing it; a redirect outside the quotes is still refused.
- **A guard for Claude Code in this repository:** `.claude/settings.json` runs
  `.claude/hooks/guard_padlocks.py` before every Edit, Write and shell command, and refuses one that
  would write `heron-autocad.config` or the D-60 policy key (exit 2). It catches the plain ways, not
  every way: it is the second guard, the first is that no file can turn a padlock on. If Python
  cannot be found the step goes ahead with a warning, so a fresh clone is never locked out.
  `.gitignore` keeps everything else in `.claude/` (local settings, worktrees) out of git.
- Tested offline: `PadlockTests`, `ConfigTests` (bridge), `tests/test_padlock_guard.py`,
  `tests/test_diagnose.py`. Live rows R1-R4 and R8 NOT RUN.

## D-58 - autocad_run_lisp waits through refused reads; it puts the variables back patiently

**Decided:** 2026-11-20, from the Luxury Suite 3 rehearsal of 2026-11-18. **Status:** in force.
After a layer-off or a `-VIEW _R` of a camera view in a heavy realistic drawing, `autocad_run_lisp`
said "timed out" in 0.2-0.5 s for an expression that had run: the first read of USERS1 that AutoCAD
refused while redrawing ended the wait. Now a refused read is not an answer: the wait goes on to its
bound, `LISP_POLL_ATTEMPTS` reads and `LISP_POLL_ATTEMPTS x LISP_POLL_DELAY` (10 s), whichever comes
first; with the D-57 filter's 3 s for the whole call and the restores, a still-busy AutoCAD gets an
answer in about 15 s at most. If AutoCAD never let one read through, the note says it
stayed busy and the expression probably ran, not "a LISP error". USERS1, USERS2 and OSMODE are put
back with up to `LISP_RESTORE_TRIES` (5) tries each; one still not put back is named in the note,
so his object snaps are never left off without a word. Pinned by `tests/test_busy_autocad_1118.py`.

## D-57 - A call AutoCAD turns away is asked again by a message filter, not by re-running the tool

**Decided:** 2026-11-20, from the same rehearsal. **Status:** in force. Adds to D-02 and keeps D-15.
`autocad_create_layer` stopped with "Could not create layer 'A-ANNO-TTLE': Call was rejected by
callee." while drawing tabs were switched. The tool-level retry of D-02 already existed; it never
saw the refusal. `ensure_layer` read the refused `Layers.Item` as "no such layer" and wrapped the
refused `Layers.Add` in a plain error; and since `undo_mark` had begun, D-15 would have refused a
re-run anyway. A second retry loop in `connection.run` would have changed nothing.
The fix works one COM call at a time. `RPC_E_CALL_REJECTED` and `RPC_E_SERVERCALL_RETRYLATER`
mean AutoCAD turned the call away without carrying it out, so asking for that one call again can
never draw anything twice. `core/message_filter.py` registers a COM message filter on the worker
thread. pywin32 has no `CoRegisterMessageFilter`, so it is a small static ctypes object.
- **The filter's rule:** its `RetryRejectedCall` asks again after 100 ms (250 ms after the first
  second), for those two refusals only. Anything else goes straight back. If Windows refuses the
  filter, Heron works as before.
- **The budget is per job, not per call:** `BUDGET_MS` (3 s) is the most one piece of work on the
  worker waits, in all. The worker resets it as it picks up each job. Many places swallow a
  refused call and go on to the next, so 3 s for each call would have held the only COM thread
  for minutes. Once a job has spent its 3 s, every refusal fails fast, as before.
- **The tool-level window:** `_with_retry` now also stops at `RETRY_WINDOW` (10 s), so its 40
  attempts can never be stretched past that by the filter's waits.
- **The wording:** `com_message` words those two refusals as "AutoCAD was busy and kept turning
  the call away", so the dozens of messages built from it say busy, not broken.
- **The swallowed refusals:** `ensure_layer` and `ensure_linetype` let a busy refusal go up as it
  is, instead of taking it for a missing name.
- **Left out:** the optional `dim_style` input for `autocad_dimension_run`. It cannot be proved
  without AutoCAD, and done wrong it gives wrongly sized dimensions
  ([ROADMAP](ROADMAP.md)). Live rows Q1-Q5 NOT RUN.

## D-56 - The installer keeps the version it replaces; releases are built from a tag

**Decided:** 2026-11-15, from Heron AI for Revit's installer (install-backup, the update check
that never installs, the check after install, the Store-app trap) and its release workflow.
**Status:** in force. `Install.ps1` reads both versions from `PackageContents.xml`, copies the
installed bundle and server to `%LOCALAPPDATA%\Heron\autocad\previous` before replacing them,
puts them back if the copy fails, and checks the version and the server's size afterwards.
`Rollback.bat` shows both versions and asks before swapping back. `CheckForUpdate.bat` asks GitHub
for the latest release and only says so. A folder under `AppData\Local\Packages` is refused,
because files written from an app's private storage never reach AutoCAD. `release.yml` builds on
GitHub's Windows machine from the tagged code, refuses a tag that is not `v` + the version in
`Directory.Build.props`, writes the zip's SHA-256 to `checksums.txt`, and publishes a pre-release.
The bundle's `AppVersion` is read from `Directory.Build.props`, so it can never differ from the
DLLs' version again.

## D-55 - Saved commands are sequences with named inputs

**Decided:** 2026-11-15, from Heron AI for Revit's saved commands (its docs/49). **Status:** in
force. A job worked out once is kept on this PC as the very steps `autocad_sequence` takes, with
`{{input}}` where a value changes; a value that is a whole `{{input}}` keeps its type (a number
stays a number). Saving checks every step as a sequence would, with each input's example, and
refuses an input used but not declared, declared but not used, or without an example. Running
fills the inputs and calls the sequence's own body inside the saved command's one job: the same
gate, Changes padlock, Keep or Discard and HERONSTOP check between steps. A saved command cannot run
another, and a sequence cannot hold one. Heron AI's docked palette that runs a command with no AI
is not copied: the server lives in the chat, so the chat runs it, with one call and no planning.

## D-54 - "Undo Heron's last change" only when nothing else changed since

**Decided:** 2026-11-15, from Heron AI for Revit's undo guard (its D-157). **Status:** in force.
Ctrl+Z undoes whatever came last, which may be the modeller's own work. `autocad_undo_last` undoes
Heron's last change in this chat only when: it is the active drawing; the plug-in saw no entity
added, modified or erased outside Heron's change jobs since (`since_last`, from the same database
events as D-50); and Heron itself did nothing since but read. With Ask to Keep on, the job's UNDO
mark makes it exact (`UNDO _Back`, then the created handles must be gone). With it off there is no
mark (D-18 is kept: no mark unless asking), so it is one `UNDO 1`, refused if Heron zoomed or showed
anything since, because that step would be the zoom. A raw command or a save after the change
leaves nothing to undo this way. One level only. `autocad_activity` lists the chat's jobs (reads
left out) from the gate's own record.

## D-53 - The modeller's answers are kept per project folder

**Decided:** 2026-11-15, from Heron AI for Revit's design basis (its D-33, and its lesson D-113: an
id inherited from the template made new projects reuse another project's answers). **Status:** in
force. A project is the folder a drawing is saved in, which a template cannot carry over; an unsaved
drawing keeps nothing. `autocad_project_notes` keeps a short named answer with the modeller's own
words and the time, in `%LOCALAPPDATA%\Heron\autocad\projects`, never in the drawing.
`autocad_status` hands them to every chat as `project_notes`, and the server instructions say: use
them, ask only what is missing, keep only what the modeller said.

## D-52 - Check lists are the modeller's sentences on a fixed catalogue

**Decided:** 2026-11-15, from Heron AI for Revit's QA checklists (its docs/50). **Status:** in
force. A check list is a named list on this PC; each line is the modeller's own sentence mapped to
one of nine catalogue checks (layer 0, Defpoints, ByLayer colour and linetype, overlapping
dimensions, layer names by pattern, xrefs found, title blocks filled, text heights), with severity,
clause and advice. Running reads the drawing once and changes nothing; each line is PASS, FAIL or
NOT RUN with the reason, never a silent pass. "before issue" ships with Heron. No free-text rules:
a check Heron cannot do is refused when the list is saved, naming the line.

## D-51 - An emergency stop the modeller presses in AutoCAD

**Decided:** 2026-11-15, from Heron AI for Revit's `HeronStop` (a stop message, sticky until
restart). **Status:** in force. **Stop Heron now** in the Heron menu, or `HERONSTOP`, marks the
plug-in stopped: `begin`, `send_quiet` and `run` are refused with "The modeller stopped Heron",
while `end`, Keep or Discard, `changes` and the erase question still answer, so a stopped job can be
put back. The command running now gets Esc. `ping` says `stopped`, and `autocad_sequence` asks
between steps. A refused `send_quiet` used to make the server type the batch over COM itself; for a
stop it now ends the call instead. Sticky until picked again (not until restart: the modeller has
no other way to lift it without closing AutoCAD). Known limit: a batch already handed to AutoCAD's
input queue runs to its end; Esc in AutoCAD is the only way to cut it.

## D-50 - The plug-in counts what a job really did; every erase gets a human yes

**Decided:** 2026-11-15, from Heron AI for Revit's changed-set report and delete question (its
D-142). **Status:** in force; amended by [D-123](#d-123---the-erase-question-can-be-switched-off-in-settings-it-is-on-at-every-autocad-start)
(2026-11-22, Ajmal asked): the modeller may switch the erase question off in Settings until AutoCAD
restarts; and by [D-136](#d-136---a-replace-edits-erase-question-undoes-the-whole-change-xref-layers-are-never-made-current)
(2026-11-23, Ajmal chose): for join, explode, trim and break the question is "Keep the change, or undo
the whole change?", and anything but Keep undoes the whole job. The server only knew what a tool said it did, and the delete check
was the chat setting its own `confirm=true`. Now the add-in hooks `ObjectAppended`,
`ObjectModified` and `ObjectErased` on every drawing and counts (`JobChanges`) while a Change, Admin
or Publish job runs: entities added and modified; entities and table records (layers, blocks,
styles) erased. An object made and erased in the same job is neither; one an UNDO brings back is no
longer erased. The server adds the count to the result (`heron_changes`) and, when the job erased
anything and Keep or Discard is not being asked, asks the plug-in to ask the modeller
(`ask_erase`). Anything but a clear "keep them erased" un-erases them in one transaction; if the
box could not be shown in time, they are brought back as soon as AutoCAD is free.

## D-49 - One AutoCAD connected is the one; two need a pick, and Heron never moves on

**Decided:** 2026-11-15, from Heron AI for Revit's session binding (its docs/25). **Status:** in
force; closes A15. `GetActiveObject` gives whichever AutoCAD registered first. Heron now reads the
address files the Heron button writes: one AutoCAD connected is used whatever COM gives; two or more
and none picked refuse every call but `autocad_use_autocad` (which runs without probing a drawing,
like status, and is audited); a picked one that closes or disconnects stops Heron with "never moves
on". A second AutoCAD is reached through one of its open drawings in Windows' Running Object Table,
so an AutoCAD with no saved drawing open cannot be reached, and says so. Picking resets the units
check: the other AutoCAD's drawing may be in other units.

## D-48 - "Diagnose Heron" is a resource that needs no AutoCAD

**Decided:** 2026-11-15, from Heron AI for Revit's `heron_diagnose`. **Status:** in force.
The question after an update is "why does it not work", and the answer is in files: the plug-in
bundle, the address file the Heron button writes, the padlock file, and the server's own code
against what is on disk. So `autocad://diagnose` reads only those, never COM and never a drawing,
and answers with AutoCAD closed. It is a resource, not a tool, because every tool goes through the
gate, which refuses when AutoCAD is not reachable: the one moment a diagnosis is needed most. It
never prints the session token. `autocad_status` carries the server and plug-in versions and says
when the chat still runs code older than its files.

## D-47 - A raw command or AutoLISP may not save, plot or export

**Decided:** 2026-11-15, from Heron AI for Revit's run guard. **Status:** in force.
Saving over a shared drawing is the one change Ctrl+Z cannot take back, and the tools that save or
export need Publish. Admin alone let `autocad_send_command` and `autocad_run_lisp` type QSAVE or
-PLOT. Two layers now: the server refuses a command string or LISP that names one of these commands
(or calls `vla-save`, `vla-saveas`, `vla-plottofile`...) and points at the typed tool; the plug-in
vetoes the same commands (`PublishGuard`) through `DocumentLockModeChanged` while a Change or Admin
job runs and for 3 s after it, when Publish is off. Read, View and Publish jobs are not watched: a
preview plots to a PNG through COM inside a Read job. The modeller's own Ctrl+S outside a job is
never touched. Known gap: an office LISP that saves through ActiveX inside a routine the server
cannot read is not caught by either layer.

## D-46 - A texture's real size is written as the map transform's diagonal

**Decided:** 2026-11-08, after the bedroom + bathroom model: 11 library textures all rendered as a
flat colour until each material's diffuse map matrix was rewritten by hand. **Status:** in force;
replaces D-42's "a texture's real-world size is not set".
AutoCAD keeps a map's size in its 4x4 map transform (the material's 16 DXF group-43 values). A map
made with the identity repeats the image every 1 drawing unit, 1 mm in a metric drawing, which
renders as a flat colour. Setting indices 0, 5 and 10 to 1/size and 15 to 1 was proven by hand that
day (walnut grain at 1000, marble at 2000), so `autocad_create_material(texture_size=...)` writes
exactly that through the .NET API: a new `Gi.Mapper` with AutoCAD's default projection, tiling and
auto-transform and only the transform changed (the API's `Transform` is read-only). The numbers
come from `TextureScale` in the Bridge, so they are tested offline. The bump map takes the same
size, as a photo and its bump image are the same tile. For a non-square image the width goes on X
(index 0) and the height on Y and Z (5 and 10), so on a wall the image's height runs up the wall;
which way a box mapping lays a face along X is **not proven**. Without a size the old behaviour
stays (identity) and the result warns. Plug-in **1.4.1**, as an older plug-in ignores the input;
the server warns when the plug-in's `set` does not list "texture size". Rejected: a default size
(a 600 tile and a 2 m slab need different numbers, and a wrong guess looks right in a preview),
and typing MATERIALMAP (sizes objects, not the material).

## D-45 - Every Heron window and the banner are drawn as Heron for Revit's

**Decided:** 2026-11-08, on Ajmal's word ("what you did for Heron AI in Revit, do the same here - no
difference: the icons, the settings window, the status bar, everything"). **Status:** in force.
`HeronWindowStyle.cs` is a port of Heron for Revit's: Surface card, top strip, Ink header with the
orange heron, ✕, Ink insets, Mist text at 92 / 72 / 55 per cent, flat brand button templates.
Bridge Status, Settings, the Keep question and `HeronSwitchWindow` (the question a padlock asks,
in place of a Windows message box, which stays only as the fallback when the window cannot open) are
built on it with Revit's layouts. The activity banner is Revit's status bar from the designer's
"Heron status bar" design, ported onto AutoCAD's own banner thread and `BannerJobs`. "Free this
AutoCAD" matches Revit's "Free this model" (`HeronHold.Free`, refused while an operation of the
holder runs). Not copied, because AutoCAD has no counterpart: the Companion button and page, and the
Keep question as a Revit TaskDialog (AutoCAD's is a Heron window). The banner stays 110 px below
AutoCAD's top edge so it clears the ribbon.

## D-44 - The padlocks live in a Settings window; the ribbon icons are Heron's brand set

**Decided:** 2026-11-08, on Ajmal's word (in Revit the icons changed and the on/off switches moved
into a window; do the same here). **Status:** in force; follows Heron AI's D-150.
The Heron tab has two buttons: **Heron** (connect, Bridge Status under the arrow) and **Settings**.
The four switches - Changes, Admin, Publish, Ask to Keep, in Revit's order - left the ribbon for
`HeronSettingsWindow`: per switch its padlock picture, its name, one line and the state as an
ON / OFF button. Pressing it runs the same `HeronActions.TogglePadlock` as the old ribbon button, so
the question on the way to the risky side and the settings file are unchanged, and the
`HERONCHANGES`-style commands stay. The cost, accepted as in Revit: the ribbon no longer shows at a
glance whether Changes is on; the banner and Bridge Status still do. The ribbon pictures are copied
from Heron for Revit's `Resources` (brand set of 2026-11-07, plus `Settings.png`); the banner's
on/off stays in the settings file, as no Revit switch matches it.

## D-43 - Heron's windows wear the Heron brand; the release has its own Remove button

**Decided:** 2026-11-08, in the tidy-and-release round Ajmal asked for after the same round on Heron AI.
**Status:** in force.
The status window, the keep question and the activity banner now take every colour from the Heron
palette (Heron AI `docs/brand/README.md`): Mist windows, Ink text, Accent for the focused choice and
the CHANGING chip, Success and Error for DONE and STOPPED, Ink glass at 92 % for the banner as in
Revit. Shades are those colours at an opacity, never new ones; `HeronBrand` in `HeronUi.cs` holds
them and `tests/test_brand_and_installer.py` fails on any other value. Manrope is first in the font
list, with Segoe UI behind it until Manrope ships. A padlock that lets Heron change the drawing
shows ON in Error (the brand's "state to notice"), not green; Ask to Keep, whose ON is the safe side,
shows ON in Success. The release zip gains `Uninstall.bat`, which lists what it removes and asks
before removing anything; refusals say what to do in plain words, and a `claude` error line no
longer stops a first install on Windows PowerShell 5.1.

## D-42 - Lights and materials are made by the plug-in; a 3D view is saved by typing -VIEW

**Decided:** 2026-11-05, for Ajmal's villa model: materials that look like the renders, and real
lights inside light blocks for a night render. **Status:** in force; extends D-40.
`autocad_add_light` and `autocad_create_material` are two more plug-in operations (`add_light`,
`create_material`, at **Changes**; plug-in **1.4.0**). Three routes were weighed. **COM** has no
light object at all, and its material object has only a name and a description: no colour, maps,
gloss or glow. **AutoLISP** could `entmake` a LIGHT, but its group codes are thinly documented and
a material's colour and maps live in nested dictionaries with no LISP call to set them; typing the
LIGHT or MATERIALS commands means answering prompts that change between releases. The **.NET API**
has `Light` and `Material` classes with every setting typed and the same in all three reference
packages (24.0, 25.0, 26.0, checked member by member), so that is the route: one object, every
setting, one transaction, as D-40 does. Lights are made in model space; `autocad_make_block`
copies them into a block like any object (COM `CopyObjects` deep-clones whatever it is given), so
a light block lights every insert. Light names are unique in model space, as AutoCAD's LIGHT
keeps them. A coloured light is a 6500 K lamp behind a filter colour. A material glows in its own
colour (the API has no separate glow colour), so `glow_kelvin` sets the colour to that white.
Only the settings asked for are written, and only their channels switched on, so a replace never
turns on, say, an empty transparency. A texture's mapping is left to inherit (AutoCAD's default,
adjusted with MATERIALMAP): its real-world size is not set, because how the API's mapper
transform reads is not proven. The tool reads LIGHTINGUNITS and warns when it is not 2; it does
not change it. `autocad_save_view(from_screen=true)` types `-VIEW _Save` over COM, as
`autocad_set_3d_view` types VSCURRENT (D-35): COM's `Views.Add` needs the direction, target and
twist written by hand, and a 3D view's numbers are not proven. Rejected: a general "set any
property" request (D-40's reason), and changing LIGHTINGUNITS or DEFAULTLIGHTING behind the
modeller's back.

## D-41 - What was taken from Autodesk's ADN-DevTech samples, and how

**Decided:** 2026-11-04, on Ajmal's "take everything useful from these repositories into Heron".
**Status:** in force. Six ADN-DevTech repositories were read in full; the AutoCAD ones gave five
things, each written fresh (two of the repositories carry no licence, so no code was copied):
`autocad_xref_tree` and `autocad_drawing_report` (reads over COM), `autocad_publish_pdf` (a
plug-in operation, `publish_pdf`, at **Publish**), the command name in "AutoCAD did not get to the
request" (the add-in follows command and LISP events), and `tools/memory_check.py`. The multi-sheet
PDF goes through AutoCAD's publisher, outside a transaction and a document lock (the publisher opens
the sheets itself), and is made from the drawing **as last saved**: a drawing with unsaved changes
is refused rather than published out of date. It never renames or moves the modeller's files, which
the sample does. Rejected: replacing `autocad_export`'s PDF route with the plot engine (the current
route works on 2027 and is pinned by tests; the publisher covers the multi-sheet case), APS Design
Automation (cloud credentials, and not the modeller's own AutoCAD) and an outside COM event
service (needs `regasm` as administrator and works round the padlocks). Detail:
[11](11-adn-repos-study.md).

## D-40 - The plug-in does what COM has no call for, one listed operation at a time

**Decided:** 2026-10-29, on Ajmal's "start the super hatch and 3D tools in the plug-in".
**Status:** in force; extends D-14. Loft, filleting, chamfering, shelling and press-pulling solid
faces and edges, thickening a surface, and Express Tools' SUPERHATCH have no ActiveX call, so the
plug-in does them through AutoCAD's .NET API. The server asks with a new bridge request, `run`,
naming one operation from a fixed list in `Heron.AutoCAD.Bridge/PluginOperations.cs`; anything
else is refused before AutoCAD is touched. `run` is allowed only inside this chat's running job,
on the drawing that job began on, and only when the job's level covers the operation (a Read job
may list a solid's faces, never fillet them): the padlock was already checked at `begin`. The
operation runs on AutoCAD's main thread (through `IdleQueue`) under a document lock in **one
transaction**: it all lands or none of it does, so every refusal can say "Nothing was changed."
No answer in time is "Outcome unknown", never "nothing was sent", because the work may still
have run. Edges and faces are picked by a word that goes by the solid's box ('top', 'vertical',
'front' as in AutoCAD's Front view), never by a face normal, or by the numbers
`autocad_list_solid_faces_and_edges` gives. The super hatch is one block of tiles inserted once and
clipped the way XCLIP clips (a spatial filter), so it moves, erases and undoes as one object.
Everything else stays on COM: a tool moves into the plug-in only when COM cannot do it. Rejected:
typing LOFT / FILLETEDGE / SUPERHATCH as commands (each waits for picks on screen, which typed
input cannot give reliably, and SUPERHATCH is an Express Tools LISP routine that may not be
installed), and a general "run this .NET code" request (it would put the whole API behind the
Changes padlock with nothing to check what it does).

## D-39 - Pattern and linetype files go in Heron's support folder, which goes on the support path

**Decided:** 2026-10-28, with `autocad_create_hatch_pattern` and `autocad_create_linetype`.
**Status:** in force. AutoCAD finds a custom hatch pattern only as its own NAME.pat on the support
search path; Automation has no "hatch from this file". So the files are written to
`%LOCALAPPDATA%\Heron\autocad\support` (or a folder the modeller names), and that folder is added
to `Preferences.Files.SupportPath` once - a change to the AutoCAD profile that stays, reported in
`support_path_added`, and refused with `add_to_support_path=false`. A linetype needs no path: it is
loaded straight from its file with `Linetypes.Load`. Both tools write files, so they sit at
**Publish**, like save and export. Rejected: writing into AutoCAD's own Support folder (Program Files
needs administrator rights and is replaced by an update) and appending to acad.pat / acadiso.lin
(an update overwrites them, and a mistake there breaks every standard pattern).

## D-38 - A wipeout is typed, because Automation cannot make one

**Decided:** 2026-10-28, with `autocad_add_wipeout`. **Status:** in force. There is no AddWipeout:
a wipeout is not among the objects ActiveX can create. So the tool types `_.WIPEOUT` with each
corner as `_non *x,y` - `*` takes the point in world coordinates whatever the UCS or dynamic input
says, `_non` keeps a running snap off it - and a blank line to close. It then checks that the newest
object in the current space is an AcDbWipeout, and if AutoCAD is still asking two seconds later it
cancels with Esc and refuses, so nothing is left half made. It goes over COM `SendCommand`, not the
plug-in's quiet input, because that one is asynchronous and the new object has to be read straight
after. Rejected: entmake from LISP (a wipeout needs its image definition and clip boundary built by
hand, unproven here) and WIPEOUT's Polyline option (it wants the polyline picked at its prompt;
corners typed as points need no pick, so a closed polyline is read for its corners instead).

## D-37 - Ordinates are refused when the datum is not the UCS origin

**Decided:** 2026-10-28, checking the code for faults like the five that failed live. **Status:** in
force. `AddDimOrdinate` takes no origin: AutoCAD measures every ordinate from the current UCS origin,
along the UCS axes. `autocad_dimension_run` promised "the datum to measure from", so with the datum
anywhere else it drew dimensions that read the wrong values (its own measured-versus-expected
check then warned, after the fact). Now an ordinate run whose datum is not the UCS origin - or world
points on a turned UCS - is refused before anything is drawn, naming the
`autocad_set_ucs(mode='origin', origin=[...])` call that fixes it. Rejected: moving the UCS for the
modeller and putting it back, which leaves a named UCS behind and rests on UCS calls not yet proven
live (rows D4, D15); the refusal costs one extra call and cannot draw a wrong number.

## D-36 - A typed scale that is a bare number above 1 is refused, not guessed

**Decided:** 2026-10-28, after `autocad_drawing_setup(scale=10)` in AutoCAD 2027. **Status:** in
force. A bare number has always been a ratio (0.02 = 1:50), so `10` read as **10:1** and set
DIMSCALE 0.1: every dimension ten times too small, with no error. A modeller who types 10 means 1:10
nearly every time, but a detail at 2:1 is real, so the server cannot know. Now every tool that takes
a scale the modeller typed (`autocad_drawing_setup`, `autocad_add_viewport`, `autocad_page_setup`,
`autocad_export`, the scale bar shape) goes through `sheets.parse_typed_scale`, which refuses a bare
number above 1 and asks for '1:10' or '10:1'. Nothing is written first. A bare ratio of 1 or less
(0.02, 1) and every written form ('1:10', '2:1') still read. Inside the server a 2:1 detail travels
as 2.0, so `parse_scale` itself is unchanged. Rejected: reading a bare 10 as 1:10 (a guess that is
wrong for every enlargement, and silent).

## D-35 - The visual style is set with the VSCURRENT command

**Decided:** 2026-10-28, after `autocad_set_3d_view(visual_style="realistic")` came back
`not_set: visual_style (Error setting system variable)` in AutoCAD 2027. **Status:** in force; it
corrects the "written with SetVariable (VSCURRENT)" in D-31, whose level (View) still stands.
VSCURRENT is a **command**, not a system variable: Autodesk documents no VSCURRENT variable, and COM
has no visual style on a model-space viewport. So the tool types `_.VSCURRENT _Realistic` (and so on)
with COM `SendCommand`, from a fixed table of ten answers, and still cannot be talked into anything
else. (Not the plug-in's quiet input: that is taken only inside a Change job, and this is View.) If
AutoCAD is still asking a second later (CMDACTIVE), the option was not taken: the tool cancels with
Esc so the next tool does not find AutoCAD waiting, and says so in `not_set`. The style cannot be read back, so the result no longer carries
`current_visual_style`; `autocad_preview` is the proof. The answers for 'shaded with edges' and
'shades of gray' (`_E`, `_G`) come from the prompt's capital letters, not from a run (row E34).

## D-34 - A read leaves no undo step: the plug-in pauses undo recording

**Decided:** 2026-10-27, after live check A30. **Status:** in force. A U typed after Claude ran
`autocad_list_entities`, `autocad_get_variable` and `autocad_preview` removed nothing; a U straight
after `autocad_batch_labels` removed the batch. Cause, in the source: reads call no command and put
no UNDO mark down, but some write through COM to look. `autocad_preview` adds a page-setup snapshot,
changes about eight layout settings, copies the snapshot back and deletes it; the first list in a
drawing adds the scratch selection set. Each COM write outside an undo group is an undo step of its
own. Now: when a **Read** job begins, the plug-in calls `Database.DisableUndoRecording(true)` on the
active drawing (only if recording was on) and turns it back on at that job's end, before replying,
so the next job never starts unrecorded. Safety nets: the next job's begin, Disconnect, the
modeller starting any command (except PLOT, which a preview may run itself), the drawing closing,
and a 2-minute deadline. The rules are in `Bridge/UndoPause.cs` (tested offline), the switching in
`Addin/UndoSwitch.cs`. **View** jobs (zoom, regen) keep their undo step, as AutoCAD's own ZOOM does.
Rejected: `UNDO _Mark` then `UNDO _Back` around each read (if the mark is missed, Back undoes the
whole session) and `UNDO _Control _None` (wipes the history). Live row A31.

## D-33 - What 3D can and cannot be automated, said out loud

**Decided:** 2026-10-26, on Ajmal's instruction to cover "all kind of 3-D modelling inside
AutoCAD... including material that for rendering". **Status:** in force, except rendering:
`autocad_render` is superseded by [D-87](#d-87---lights-are-listed-and-switched-by-the-plug-in-the-sun-default-lighting-and-exposure-are-variables) (removed 2026-11-21, #158).

Researched before building, because guessing a COM signature wrong can destroy a model. What
was confirmed and built: `AddEllipticalCone`, `AddEllipticalCylinder`,
`AddExtrudedSolidAlongPath` (SWEEP), `SliceSolid`, `CheckInterference`, `Rotate3D`, `Mirror3D`,
and the entity `Material` property.

Three things are **not** built, and that is the decision:

**`SectionSolid` is not built.** AutoCAD's own conceptual docs name it, but no parameter list for
it could be found in any reference. A wrong signature here would mangle a solid, so
`autocad_slice_solid` covers sectioning instead - cut it and look at the face.

**Materials cannot be created.** Every entity has a string `Material` property and setting it
works, but there is no automation route into Autodesk's material library. So `autocad_apply_material`
applies what is already in the drawing and, when a name is not there, **lists what is** and says
the Materials Browser is the way in. It does not pretend to create one.

**A material carries no density**, so it cannot give anything a weight. MASSPROP and
`autocad_solid_properties` both behave as if density were 1. The `model_part` prompt already
multiplies volume by a density the AI must state out loud; assigning "Steel" changes how a solid
looks and nothing else. Both tools say so, because the opposite assumption would put a wrong
weight on a drawing.

**Rendering has no automation call at all.** The only route is the `-render` command, so
`autocad_render` drives that - which is why it is **ADMIN**, the only new tool that is. Its
docstring carries the two real risks: the prompt wording differs between releases so the command
can stall, and script rendering has been reported to drop objects that render correctly by hand.
For a picture to look at, `autocad_preview` is instant and needs no padlock.

**`autocad_check_interference` is CHANGE, not READ**, although it only reports. AutoCAD builds the
overlap as a real solid in order to measure it. With `create_solids` off each one is removed again,
but the drawing was written to, and by D-31 the level belongs to the tool rather than to the call
it happens to make. Row F11 exists to prove the clean-up works.

## D-32 - A tool is not a fragment, but it carries the same five padlocks

**Decided:** 2026-10-26, on Ajmal's question: "these tools, it is same like
fragments in Heron AI - am I right?". **Status:** in force.

Checked, not assumed. `archive/revit_encl/heron_send.py` sends Heron AI's
fragments as five operations - `run_fragment_read`, `run_fragment_show`,
`run_fragment_write`, `run_fragment_publish`, `run_fragment_admin`. This
server's `core/risk.py` carries exactly those five: **READ / VIEW / CHANGE /
PUBLISH / ADMIN**, where VIEW is Heron's `show`. Same five, same order, same
meaning. So the padlock idea is shared, and it should stay shared: if Heron
adds a level, this repo follows.

**The unit of work is not the same.** A Heron fragment is C# **source sent in
at run time**: `heron_send.py` reads a `.cs` file and passes `source`, `needs`,
`values` and `apply`, and Revit compiles and runs it. A tool here is a fixed
function already compiled into the server, with a Pydantic schema, a level and
tests. Nothing new can be sent in - except `autocad_run_lisp`, which is
precisely why that one is ADMIN.

**Which is why findability is the work, not more tools.** A fragment is written
for the job, so it is always exactly right and never has to be found. A fixed
set of 101 has the opposite problem: the right tool exists and nobody can see
it. So every tool carries `Use when:` bullets in a draftsman's own words, with
`Don't use when:` naming the better tool, and `autocad://tools` lists the lot
grouped by padlock, built from the live registry so it cannot go stale.
`tests/test_tool_index.py` makes it a rule rather than a habit.

## D-31 - Looking at a model in 3D is a View tool

**Decided:** 2026-10-26. **Status:** in force.
`autocad_set_3d_view` sets the view direction and the visual style. Nothing in
the drawing moves, nothing is created, nothing is deleted - it changes what is on
screen, which is exactly what the **View** level is for, and the level
`autocad_zoom` and `autocad_regen` already sit at.

The argument against was that the visual style is written with `SetVariable`
(VSCURRENT), and `autocad_set_variable` is ADMIN. But the level is a property of
the *tool*, not of the call it happens to make inside: this tool writes one
named variable from a fixed list of ten style names, and it cannot be talked
into writing anything else. Putting it behind Admin would mean a modeller had to
turn on the most dangerous padlock in the product to look at their own model from
the front, which is backwards.

The viewport's own quirk is handled rather than worked around: a viewport's
changes only take effect once it is made active again, so the tool reassigns
`doc.ActiveViewport` after setting the direction, and says in `not_set` when
that is refused.

## D-30 - A shape is a pure generator, drawn through the batch engine

**Decided:** 2026-10-26. **Status:** in force.
`autocad_make_shape` draws 24 named shapes. Each one could have been a COM
routine of its own. Instead each is a **pure function** in `acad/shapes.py` that
returns a list of operations in exactly the shape `autocad_batch_draw` takes,
and the tool hands that list to the one shared engine (`draw_operations`).

Three things follow, and they are the reason:

* **The geometry is tested without AutoCAD.** A flat pattern is checked by
  measuring whether its arcs are as long as the girths they must roll onto -
  real arithmetic against a real requirement, on a Linux CI runner.
* **It is fast and atomic for free.** One round trip, one undo step, and
  `coords='ucs'` already works, because all of that lives in the engine.
* **Nothing is duplicated.** `autocad_make_shape`, `autocad_add_centre_marks`
  and `autocad_add_revision_cloud` all generate operations and all go through
  the same validation and the same sender.

Two things had to be added to the batch to make it possible, and both are
improvements in their own right: **bulges** on a polyline (DXF group 42), so a
slot, a rounded corner, an elbow and a flat pattern stay *one object* instead of
a pile of loose arcs; and **justification** on text (groups 72, 73 and 11), so a
bubble's number sits on its point.

What the shape library is **not**: an office block library. A block carries the
office's own line weights and its attributes, and is better. The furniture
shapes (bubbles, section marks, north points, scale bars) exist for the drawing
that has no block library to hand, and the tool says so.

The gear says plainly in its own docstring that `show_teeth` draws a
straight-flank representation at the pressure angle and **not** a generated
involute, so nobody cuts a gear from it.

## D-29 - A sequence spends the Changes padlock and nothing more

**Decided:** 2026-10-26. **Status:** in force.
`autocad_sequence` runs several tools in one call. It cannot go back through the gate to do it: the
gate holds an `asyncio` lock for the whole call, so a nested `guarded()` would wait on a lock the
sequence itself is holding. So each step's **undecorated body** is called directly
(`tool.fn.__wrapped__`), which means the sequence, not the gate, is what stands between a step and
the drawing.

Therefore the ceiling is in code and is tested: a sequence refuses any step at the **Publish** or
**Admin** level, and refuses a sequence inside a sequence. It is itself a Change tool, so it can do
exactly what the Changes padlock already allows and can never save, plot, run a command or evaluate
AutoLISP on the way. `tests/test_sequence.py` asserts this against every registered Publish and
Admin tool by name, so a new one is covered the day it is added.

Every step's arguments are validated against that tool's own schema before the first step runs
(the rule `autocad_batch_draw` already follows: a call that cannot be completed changes nothing).
Undo: each step keeps its own undo step, and any group a step leaves open is closed at the end —
the same hazard `autocad_batch_draw` handles in AutoLISP. Whole-call atomicity is the **Ask to
Keep** padlock's job, not this tool's.

## D-28 - Drafting settings are a Change tool, written from a fixed list

**Decided:** 2026-10-26. **Status:** in force.
`autocad_set_variable` is **Admin** because it will set any system variable: an escape hatch, and
rightly gated. But a modeller cannot be asked to turn on the Admin padlock to set the drawing's
units, and setting units is not an escape hatch.

So `autocad_drawing_setup` and `autocad_create_styles` are **Change** tools that write only from a
list kept in `tools/settings.py`: `DRAWING_VARIABLES` for the drawing, and names beginning `DIM`
for a dimension style. The list is in code, not in the request, so nothing a caller writes can widen
it — the same principle as `core/risk.py` itself. A test asserts that everything
`plan_settings` can produce is on the list, and that `plan_dim_style` refuses a name outside the DIM
family.

Both report the old value beside the new one, and `dry_run` shows the whole plan without writing.
`autocad_set_variable` stays Admin for everything else.

## D-27 - Coordinates are world coordinates, and Heron says so

**Decided:** 2026-10-26. **Status:** in force.
Every coordinate AutoCAD's Automation API takes or returns is a **World** coordinate, and `entmake`
writes world coordinates straight into the database. The modeller works in the UCS they set. Two
honest options: convert silently everywhere, or say so and offer the conversion.

Converting silently was rejected: it would have to guess on a tilted UCS, and it would change what
every existing tool means. So:

* world stays the contract for every tool;
* `autocad_status` reports the drawing's UCS and adds a plain `ucs_advice` sentence when it is not
  the world one — and the gate already forces `autocad_status` before any change (D-19), so the warning always
  arrives first;
* `autocad_get_ucs`, `autocad_set_ucs` and `autocad_convert_points` (AutoLISP's `trans`) make it
  workable;
* `autocad_batch_draw` takes `coords="ucs"` and converts every point and angle in Python before a
  single expression is sent, so the conversion is tested without AutoCAD;
* a tilted UCS is **refused** for a flat 2D request rather than guessed, and says to convert the
  points instead.

The transform is built from `UCSORG`, `UCSXDIR` and `UCSYDIR` rather than
`Utility.TranslateCoordinates`: those three are documented, read-only, saved with the drawing, and
the arithmetic from them is pure Python that `tests/test_coords.py` checks without AutoCAD.

The single-entity `autocad_draw_*` tools do not take `coords` yet; adding it means converting each
tool's rotation and its planar vertex lists as well, which has no live check behind it today
([ROADMAP](ROADMAP.md)).

## D-26 - Lee Mac's ideas are rebuilt as Heron tools; his code never enters the repository

**Decided:** 2026-10-26, Ajmal: *"study lee-mac.com word by word ... make it part of this mcp"*.
**Status:** in force.
His terms need written consent to redistribute and forbid commercial use, which this public MIT
repository cannot promise, so no Lee Mac code is copied, translated or bundled. Each idea is written
fresh from the AutoCAD ActiveX reference, tested without AutoCAD, and credited in
[08](08-lee-mac-study.md). First four: count blocks, total length, dynamic block get and set; the rest followed the same
day (every idea on the list, plus add-ons), with the shared geometry in `acad/geometry.py`.

## D-25 - The drafting rules ship inside Heron

**Decided:** 2026-10-26, Ajmal: *"bring that drafting rules also"*, after asking whether anyone who
downloads Heron gets the same neat drawings. **Status:** in force.
The rules lived only in one chat. They are now in the server's instructions (sent to every AI on
connect) and the `draw_detail` prompt, with [07](07-drafting-rules.md) as the readable copy. Lee Mac's
programs are studied for ideas only: his licence allows private/organisation use and forbids
redistribution, and this repository is public, so his code is never copied in; ideas are
re-implemented and credited.

## D-24 - Labels are leaders in Ajmal's TLD style, or multileaders; parts are blocks

**Decided:** 2026-10-26, on Ajmal's instructions after the roof pipe-support detail: labels must be
real leaders ("L shaped, and angled if needed ... multileader also, both options"), following his
`TextLeader_V4.lsp`; and *"elbows and everything should be blocks ... otherwise the manual drawing
person cannot do anything"*. **Status:** in force.
`autocad_add_label` makes MTEXT + LEADER (TLD geometry, `shape` L or angled) or one MLEADER. Leaders and
dimensions made over COM get the drawing's DIMSCALE, which COM does not apply. A "make block from
objects" tool comes next, so details are built from named blocks instead of loose lines.

## D-23 - The generator scripts are removed

**Decided:** 2026-10-26, on Ajmal's instruction: *"Remove all generators, including the folder."*
**Status:** in force. Supersedes D-07 (generator paths) and the generator half of D-06.
The `generators/` folder (AHU, CCTV and pole-enclosure scripts) was project work, not part of Heron,
and normal use never makes such scripts: Heron draws straight into AutoCAD. The drawings they made
stay on Ajmal's PC. The scripts are recoverable from git history, commit `a443df4` (main before removal).

## D-22 - Batch input goes through the plug-in with echo off

**Decided:** 2026-10-26, from the live F2 check. **Status:** in force.
Sent over COM, every batch piece was echoed into the command history. The plug-in now takes the
pieces (`send_quiet`) and types them with `SendStringToExecute(..., echoCommand: false)`. It accepts
them only inside this chat's running CHANGE / PUBLISH / ADMIN job, so it adds no new way in: the
padlock check at `begin` already covered the job. Without the plug-in (or an older one) the server
falls back to COM SendCommand. Each piece also returns nothing printable (`(princ)`). Side effect:
batches run inside AutoCAD and are about 8x faster (0.17 s against 1.4 s for 41 objects).

## D-21 - Batch drawing sends expressions; it never loads a file

**Decided:** 2026-10-26, from live check A21. **Status:** in force.
Loading the batch `.lsp` from `%TEMP%` made AutoCAD's SECURELOAD ask "Unsigned Executable File" on
every batch. The batch is now sent as short expressions (under 600 characters each, `build_chunks`),
like typed input, so no file is loaded. Rejected: adding `%TEMP%` to TRUSTEDPATHS or setting SECURELOAD
to 0 (weakens the modeller's security), writing the file into the trusted plug-in folder (generated
code in a trusted place), and reading the file back with `eval` (sidesteps the security check rather
than respecting it). The old error text that advised setting SECURELOAD to 0 is gone.

## D-20 - A double-click on a ribbon switch counts once

**Decided:** 2026-10-26, from the first live checks. **Status:** in force (built; live row A20 NOT RUN).
The live log showed padlocks flipping on and straight back off within 0.4 s: modellers double-click.
A second click on the same switch within 0.7 s is ignored (`RepeatClickFilter`).

## D-19 - Units are checked before anything is changed in a drawing

**Decided:** 2026-10-26, on Ajmal's instruction during the live checks: *"Whenever you are in one
drawing for the first time, at that time you have to understand the unit."* **Status:** in force.
A CHANGE, PUBLISH or ADMIN call is refused until `autocad_status` (or `autocad_create_drawing`) has run
on that very drawing in this server; switching or opening a drawing does not count, and reading does
not count. The live check showed why: Drawing1 was in inches, Drawing2 in millimetres.
Replaces the looser D-17 re-arming rule.

## D-18 - Discard goes back to an UNDO mark, and only on a clear answer

**Decided:** 2026-10-26, after the final review. **Status:** in force. Supersedes the "UNDO 1" design.
`UNDO 1` undid the plug-in's own zoom, missed layers a batch made, fired on delete previews that wrote
nothing, and fired when the pipe broke. Now: the plug-in says at `begin` whether it will ask; only then
the server puts `UNDO _Mark` down before the work; it asks only when the call really wrote (a write
counter in `core/connection.py`); Discard is `UNDO _Back`, then the created handles must be gone; a
failed question keeps the change and says so; UNDO off (UNDOCTL) means "cannot discard", said plainly.
The Keep box closes itself as Discard after 9 minutes, before the server's 10, and a question the
plug-in gave up on can never pop up later (`OneShotWork`).

## D-17 - Status always answers; resources go through the gate

**Decided:** 2026-10-26. **Status:** in force.
`autocad_status` always answers with `"heron": {connected, message}`, so a chat can always tell the
modeller how to connect. While AutoCAD is not connected it returns only that block, never the
drawing's name, path or contents (changed after the final review); under `--no-bridge` it says
Heron is off. MCP resources call the matching gated tools,
so a resource read is refused and audited exactly like a tool call.
