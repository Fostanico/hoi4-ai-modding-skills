# Native crash reverse engineering

Use this workflow only for crash and compatibility diagnosis of a lawfully
controlled game copy, dump, and mod setup. It is an operational safety baseline,
not legal advice. Applicable law, licence terms, employment or school policy,
and the facts of the requested act can change the result.

## Evidence and consent ladder

Match each action to the user's request and existing authorization. A request
to diagnose supplied crash evidence covers ordinary read-only inspection of
that evidence. Reuse authorization that already covers the intended stage;
do not ask again merely because a tool, function, or stage label changes.
When an action exceeds that scope, explain what it will access, change, or
disclose and obtain authorization for that action. Read-only diagnosis alone
does not authorize installing tools, launching or attaching to a live process,
or uploading evidence.

### Stage 0: logs and supplied evidence

Read the crash package, fresh logs, metadata, mod source, enabled dependency
source, and the user's exact pre-crash actions. Preserve original dumps and
record build, module, path, size, and timestamp metadata. Hash only the specific
artifact when exact identity or suspected corruption is an open question;
routine local analysis does not require a digest. This stage alone does not
authorize launching the game, installing tools, attaching a debugger, or
reverse engineering native code.

Do not make ordinary log/source inspection conditional on a jurisdiction
questionnaire or legal web research. Address a concrete authority or access
issue if one arises, without blocking independent authorized inspection.

### Stage 1: minimum necessary WinDbg analysis

Inspect the supplied dump read-only with the existing WinDbg or CDB
installation within the requested diagnosis. Record the exception context,
stack, modules, relevant registers, and nearby memory. These basic observations
do not by themselves trigger a jurisdiction questionnaire or legal lookup.

For native-code inspection, ensure the authorization covers necessary narrow
disassembly and RTTI/vtable inspection. Reuse established lawful-access and
location facts, and apply the conditional legal check below. Inspect only
enough code to identify the affected engine class or mod-facing contract;
ask only for missing facts that could change that decision.

Classify confidence:

- **High:** the faulting instruction and operands, native object/class chain,
  specific script or data object, and an independent contradiction or
  concurrency/lifetime fact all agree.
- **Medium:** the native class and call path are credible, but the exact script
  object or corrupting writer is not identified.
- **Low:** the theory rests on the last log line, module presence, an export
  offset, or a generic access violation.

Stop at high confidence unless another narrowly stated question remains. At
medium or low confidence, report what is missing. Proceed to Stage 2 only if
it can resolve that gap and is already authorized; otherwise ask about that
specific expansion. Do not silently broaden the analysis.

### Stage 2: maximum lawful static diagnosis

When this scope is authorized and the conditional legal/terms check below is
satisfied, reusing a still-applicable check from this task:

1. Detect an existing compatible Ghidra and JDK before downloading anything.
2. Acquire verified tools only if needed and authorized, reusing existing
   permission that covers their installation.
3. Analyze only the executable and modules needed for the crash question.
4. Map dump module base plus RVA into the matching binary.
5. Use strings, xrefs, RTTI, vtables, call graphs, decompiler output, structure
   recovery, and nearby constructors/destructors to reconstruct the relevant
   object path and lifetime.
6. Map the native path back to current script objects using identifiers,
   category ownership, token lengths, source strings, and dependency content.
7. Compare all active threads, locks, and parallel evaluators before concluding
   that a bad pointer was produced by the current thread.
8. Preserve notes as offsets, pseudocode summaries, and evidence statements.
   Do not publish substantial decompiled expression or unrelated proprietary
   implementation details.

"Maximum lawful" means the deepest analysis necessary for the compatibility
question, not unrestricted exploration. Never bypass DRM, anti-cheat, account
controls, authentication, encryption, or other access controls; extract
secrets; patch the executable; redistribute binaries; or investigate unrelated
features.

If confidence remains below high, state the unresolved writer, lifetime, or
reproduction question. Enter Stage 3 only when it can answer that question and
the user's authorization covers the proposed live actions; ask only if it does
not.

### Stage 3: authorized dynamic diagnosis

This stage launches or attaches to a live process and can expose more user data.
Before it begins:

- check whether location, execution environment, scope, or relevant legal/terms
  facts have materially changed; reuse the existing assessment when they have not;
- ensure explicit authorization covers launching the game and attaching a
  debugger; do not repeat an already answered permission request;
- use offline single-player, the target mod, and only exact dependencies;
- back up saves, profiles, playsets, and launch options;
- exclude multiplayer, anti-cheat, DRM bypass, and third-party confidential
  data;
- tell the user that full dumps can contain paths, account names, chat text,
  document fragments, and other process memory; keep them local unless the user
  separately approves transfer.

Ensure the terms assessment covers any proposed automated launch or interaction;
reuse a current assessment of the same operation. If automation is prohibited
or a material restriction remains unresolved, a manual launch may address that
automation issue. It does not settle whether debugger attachment itself is
permitted; resolve that question separately before attaching.

Choose the least invasive probe that can answer the open question:

- Create a full user-mode dump at the relevant state with WinDbg `.dump /ma`,
  or configure a local Windows Error Reporting dump for the target executable.
- Put a hardware data breakpoint such as `ba w4 <address>` or
  `ba w8 <address>` on the suspicious field. Match access width and alignment,
  and remember that x86/x64 hardware breakpoint slots are scarce.
- For heap objects whose addresses change, first break on the identified
  allocator, constructor, script-object creation path, or lookup; recover the
  object address and field offset for that run, then install the data
  breakpoint.
- Record module base/RVA, object allocation and destruction, thread, lock
  ownership, old/new field values, and the script object active at each hit.

Do not patch instructions or data to force a result. Reproduce the smallest
scenario, stop when the cause is established, record the relevant evidence, and
restore any settings changed for the test.

## Tool acquisition and safety

Version numbers are time-sensitive. On 2026-07-24, the current verified Ghidra
release was 12.1.2 and its release documentation required a 64-bit JDK 21.
The official SHA-256 for that release archive was
`b62e81a0390618466c019c60d8c2f796ced2509c4c1aea4a37644a77272cf99d`;
this value identifies 12.1.2 only and must not be reused for a later release.
At execution time, resolve the latest stable official Ghidra release and follow
that release's JDK requirement; for a JDK 21 requirement, select the latest
Eclipse Temurin 21 LTS GA build for the user's OS and architecture. Never use a
GitHub-generated "Source code" archive as the Ghidra release package.

Official sources:

- Ghidra releases: <https://github.com/NationalSecurityAgency/ghidra/releases>
- Ghidra repository and installation requirements:
  <https://github.com/NationalSecurityAgency/ghidra>
- Eclipse Temurin releases: <https://adoptium.net/temurin/releases/>
- Adoptium release API: <https://api.adoptium.net/>

For every download:

1. Ask for download/install consent and prefer a portable archive where
   practical.
2. Resolve the final URL under the official publisher's domain or official
   GitHub release, and reject mirrors, ads, nightly builds, and early-access
   builds unless the user specifically requested one.
3. Record version, official URL, and byte size. Avoid a separate digest when
   no published reference or specific integrity question exists.
4. When the publisher provides a checksum, verify that downloaded executable
   or archive against it once. For a Windows installer, require a valid
   Authenticode signature from the expected publisher. These checks concern
   externally acquired executable tools, not ordinary mod data files.
5. Scan the file with the installed antivirus. Inspect archive entries for
   absolute paths, `..` traversal, links escaping the destination, and
   unexpected launchable files before extraction.
6. Extract into a new isolated directory. Do not overwrite an existing tool
   installation and do not load third-party Ghidra extensions.
7. Stop on a mismatched published checksum, invalid signature, unexpected
   redirect, or antivirus finding. Report it instead of executing.

Keep the analyzed binary, Ghidra project, dumps, and reports local. Do not
upload them to public malware scanners, cloud decompilers, or repositories
without separate permission and a rights/privacy review.

## Jurisdiction routing

Do not ask every user for a jurisdiction. Logs, mod source, and basic dump
facts are not a reason to start a legal questionnaire. For necessary narrow
native inspection, reuse established authorization, lawful access, and location
facts unless a concrete restriction or material uncertainty calls them into
question. Deeper analysis follows the triggers in the next section.

When a legal check needs location facts, ask where the user is physically
performing the analysis and where the computer/process and analysis tools
actually run. Account for a remote host only when one is involved. Identify
the relevant country or territory, and a member state or subdivision when
needed; "the EU" alone does not identify a member state's implementing law.
Language and nationality do not establish the applicable law.

Physical location is a starting fact, not a complete choice-of-law conclusion.
Copyright protection, contractual obligations, and access restrictions can
involve different laws; a court's conflict-of-laws rules may matter. A licence
may select contract law, and habitual residence may matter for consumer rules.
A holiday does not by itself establish a new habitual residence. Do not ask the
user to select a preferred law or treat that selection as legally conclusive.
Travel or a changed remote execution location can require revisiting the
dependent advanced operation, but does not block ordinary log inspection.

Ask only for facts missing from the task that could change the proposed action:
lawful access/licence, actual locations, purpose, a relevant contract or
workplace restriction, or an access-control issue. Do not collect a standard
checklist from every user. If location is the missing fact, use one factual
question in the user's language, for example:

- English: "Where will you perform this analysis, and where will the computer
  and analysis tools run? Please identify any remote host and its location."
- Simplified Chinese: "本次分析时你实际在哪个国家或地区，电脑及分析工具在哪里
  运行？如果使用远程主机，请说明它的所在地。"

### Live legal and terms check

Perform a targeted current-law/terms lookup when moving into deeper
decompilation, structure recovery, or live debugger work without an applicable
assessment, when a concrete licence/access/authority issue arises, or when
material location, execution, scope, law, terms, or rights facts change.
Necessary narrow fault-site inspection is not by itself a demand for a new
lookup. Reuse an assessment that covers the same operation and unchanged facts
within the task; do not restart it for each caller, tool invocation, or stage.

This is a proportional workflow rule, not a claim that private diagnosis is
legal everywhere. The skill does not maintain a worldwide legal clearance,
fixed legal URLs, domain allowlists, or an arbitrary expiry period for checks.

1. Search in the relevant jurisdiction's language for current primary law and
   official guidance on the particular act: program observation/testing,
   error correction, interoperability, decompilation, or debugger attachment.
   Discover the responsible legislature, official legislation database, or
   competent authority at execution time; verify the publisher and applicable
   territory rather than relying on a domain suffix or a search snippet.
2. Read the current consolidated text and relevant conditions. Check effective
   dates, amendments, local implementation, and any applicable copyright,
   technical-protection, contract, trade-secret, or access restrictions. Do not
   treat a remembered article number, old translation, or archived page as
   confirmation of the current rule.
3. Discover and read the current game publisher's EULA and the distribution
   platform's terms, including Steam's terms when the copy uses Steam. Check
   the requested diagnosis and any proposed automated interaction separately.
   A statutory exception, contract term, platform rule, and user authorization
   are separate considerations; one does not automatically settle the others.
4. In the existing task notes or response, record relevant location and rights
   facts, the intended act, sources actually consulted, source revision/effective
   date when available, access date, and
   the narrow conclusion or unresolved issue. Cite the URLs found in this
   lookup there; do not copy them into the skill, plugin manifest, or a fixed
   list of required websites. A research citation is not a standing network
   dependency or an endorsement of this community-maintained skill.
5. If a triggered check cannot resolve a material legal question, including
   because browsing is unavailable, state that specific gap and pause only the
   operation that depends on it. Continue authorized log/source/basic dump
   inspection that does not depend on the unresolved issue. Absence of a
   worldwide legal survey is not a blocker; do not invent a legal clearance or
   substitute model memory for a needed current check.

Recheck only the affected conclusion when material facts or relevant law/terms
change during the task. Keep findings specific to the proposed operation; this
workflow does not provide a blanket legal clearance for reverse engineering.

## Field-tested native-analysis lesson

In one HOI4 crash, the final `error.log` entry concerned equipment-variant
creation, but the native stack was evaluating decision AI. The access violation
occurred in a fixed-length string comparison for an `event_target:` token. RTTI
and object traversal led through country AI, decision status, decision,
decision category, compound triggers, a meta trigger, and a tag trigger. A
register held ASCII-shaped garbage where the captured object memory held a
valid country tag. Other worker threads were evaluating the same category and
contending on the same lock.

The category identity and token length mapped the object to one dependency
decision containing repeated dynamic tag meta-triggers. This supported an
engine lifetime/concurrency defect, with that dependency decision as a trigger
surface. The target mod did not define or override the decision; its other
errors could at most be timing amplifiers. Equipment errors remained real but
separate defects.

General rules:

- The last log line is temporal correlation, not a crash cause.
- Follow the faulting operands and native object chain, then map it to script.
- Compare register state with captured object memory; a callee that cannot
  produce the observed corruption points to stale, raced, or freed state.
- Inspect all threads and locks before blaming the current evaluator.
- Use RTTI, vtables, string lengths, identifiers, and category ownership
  together; no single clue is enough.
- Separate direct engine cause, script trigger surface, timing amplifier, and
  unrelated log defects.
- Report confidence explicitly and escalate only when the next stage can
  resolve a named missing fact.
