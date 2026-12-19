# MantleOS · Independent organisms

**Standalone build blueprint · 12 December 2026 · Engram projection revision · Preserving observability during simplification**

The Heart starts the Brain on the first beat. A persona-free MIND helps build the organism. At first personal activation the BODY establishes a fixed Persona, its PRIMER and a private Body Key. From then on, the PRIMER comes first in every cognitive call. A participating AppAI can share the authorized input with an independent NetAI. Each continues to work if the other disappears. Portable Engram Tissue can also extend a parent into another NEST as a synchronized pseudopod, without creating a new individual.

Give a coding agent this file in an empty workspace. It contains the design, construction method, examples, executable checks and acceptance criteria. No prior conversation, repository, specimen, model account or companion file is needed to begin. The offline suite uses Python 3.11 or newer and its standard library. A real installation will supply its own application, operating permissions, private key service and model bindings.

**What to build.** Give an existing application an autonomic nervous system. Let it discover and connect to its own structure before it has any idea what that structure means. Give it a way to test its interpretations against the same consequences a person can observe. Let it turn a verified relationship into a reusable part. Keep the founding laws fixed.

**Continuity is a design requirement.** An AppAI can wake with its entire provider session gone. Its BODY must still know who it is, which capabilities work, what changed, what remains unresolved and where to find the evidence. Each cognitive event gets a bounded view of one continuing life. A full model window never forces rebirth.

**The first success looks like this.** An unnamed function returns five. The application's face shows six. A fresh observation from each pathway lets the BODY detect disagreement without a MIND call. If the next operation also returns five but the display never refreshes, the BODY can tell that the visible five belongs to the last action. If the face cannot be read, the BODY reports uncertainty. If the nerve fails, the human can still use the application. A file-save check uses the same comparison on requested and received bytes.

| Read in this order | What the section settles |
| --- | --- |
| [1 · Foundation](#foundation) | What may change, what needs proof and what a CELL means |
| [2 · Development](#development) | How to grow, repair and simplify while preserving evidence |
| [3 · Heart](#heart) | Inherited kernels, reconstructed Brain, grown nerves and readiness |
| [4 · Cognition](#cognition) | Time, energy, attention, prediction and self-reflection |
| [5 · Continuity](#continuity) | Activation, immutable PRIMER, Body Key and restart |
| [5A · Continuous VCW](#vcw) | Append, project and resolve at a heartbeat |
| [5B · NetAI](#netai) | Voluntary one-way observation and independent cognition |
| [5C · Memory maintenance](#maintenance) | Repair retrieval, archive evidence and preserve lineage |
| [5D · Engram pseudopods](#pseudopods) | Carry Tissue, extend a parent and return experience |
| [6 · Return to Math](#return-to-math) | Deriving Elements and testing their necessity |
| [7 · Build order](#build-order) | The smallest deliverable, progression and stopping conditions |
| [8 · Acceptance](#acceptance) | Evidence required to claim a working build |
| [9 · Offline experiment](#offline-experiment) | One executable appendix for both the Heart and a million-event lifetime |

**How to read requirements.** The founding laws and required outcomes govern. The two marked Anchor tables are executable specifications for the first build. Defaults are explicit choices for testing and can be revised by the owner. Examples illustrate scope. An untested requirement stays open even if its example works. The offline suite demonstrates selected behaviors. Production readiness requires the checks in §8.

<a id="foundation"></a>

## 1 · Foundation

### Three forms, one set of laws

| Form | Where the BODY comes from | Decisive test |
| --- | --- | --- |
| AppAI | An existing application plus its integrated autonomic nervous system. The application and its installation are the organism's working environment. | A person and the AppAI use the same native capability. The native task survives loss of the added intelligence. |
| Engram | Portable memory Tissue, ordinarily part of an AppAI. A container, for example a PNG, can carry selected Tissue and the opening needed for active embodiment in an authorized NEST. | Transfer and resume continuity without transferring host authority; when projected, extend the parent and reconcile returned experience. |
| BioSoftware | Anchor Code defines the software's own behavior. A common interpreter or generated Micro Code realizes it without a pre-existing application for a BODY. | Rebuild the declared task from the Anchors and shared primitives alone. |

An **Engram** need not be an independent organism. Its ordinary role is memory Tissue. It can be made active as a portable BODY or as a pseudopod carrying its parent AppAI’s PRIMER. Its role and lineage must be explicit: a projection continues the parent’s identity, whereas a separately activated successor has its own identity. A **Familiar** is a particular representative use: an Engram can extend a human owner’s reach, with its own coded Persona and delegated responsibilities. See [§5D](#pseudopods).

A **NetAI** uses the AppAI form and has its own Heart, BODY, MIND, SELF and experience. Additional sensory connections expose participating organisms’ permitted model inputs. A network can be its field of observation without giving it command of any participant. See [§5B](#netai).

**NEST** means the installation and the resources the host makes available there, including permitted commands. Presence, access and permission are separate facts. The **Face** is what the user can perceive or manipulate. The **Heart** owns development and the ordering of cognitive events. The **Brain** carries requests to replaceable cognitive providers. The **BODY** retains state, judges which effects may occur and remains useful when providers fail.

**SELF** is the current, evidence-backed account of the individual and its working relationships. **Persona** is the fixed set of individual rules for judgment and communication. The same Persona can inhabit different individuals. The **PRIMER** is the canonical opening of personal cognition, carrying those rules and the organism’s founding commitments. SELF, the present task and learned beliefs can change while that opening stays fixed. **Virtual Context Window (VCW)** means the BODY’s continuous memory and the means of presenting a relevant portion to cognition. Each individual can have many working views of its VCW.

### Fixed laws

| Law | Enforce at every depth | A single falsifying case |
| --- | --- | --- |
| L1 · Defined relationships | Declare inputs, prior state, time, permitted outputs, missing evidence and stopping behavior. Every admitted case has one defined disposition. | An invalid value silently becomes a valid zero. |
| L2 · Causality | Read one accepted prior state. Publish the next state together. Feedback crosses an explicit delay or bounded check. | A later sample changes the result recorded for an earlier one. |
| L3 · Conservation | Reserve bounded work and account for consumption. Children share the allocation. | A retry recreates spent tokens. |
| L4 · Authority | Effects require an independently granted scope at the moment of use. Composition cannot enlarge it. | A proposal, archive, historical approval or model output authorizes itself. |
| L5 · Evidence | Bind a claim to its scope, version, observation and a way to be wrong. Preserve the distinction between observation, inference and verified consequence. | A predicted save becomes a successful save without a receiver observation. |
| L6 · Continuity | Retain causal history and the state needed to resume. Revisions preserve previous evidence and a tested path back. | Restoring an earlier program discards later experience. |

Install the laws and their checks outside the artifact's revision authority. A new generation may change its Cells, Elements, compositions and implementations. It cannot revise a law, weaken the verifier or certify itself. Mathematical proof establishes consequences under stated assumptions. Observation establishes whether those assumptions describe this BODY.

### From experience to working software

A **CELL** captures one independently challengeable idea from an interaction. For this build use the smallest claim whose removal changes a required consequence. Record the subject, relationship, scope and supporting or contrary evidence. “The function returned five” and “the user saw five” can fail independently. They deserve separate Cells. Many tokens can support one Cell and a single heartbeat can produce several. Keep raw observations distinct from interpretations.

An **Element** is a reusable, versioned relationship with a domain, consequences, limits and a counterexample. An accepted Cell can motivate an Element. **Anchor Code** declares what must hold. **Micro Code** realizes it. A **Molecule** is a working composition of Elements. Related Anchors form **Tissue**. Give Tissue an **Organ** boundary when a coherent responsibility can be checked independently or an effect needs isolation. A functioning artifact can propose new Cells and Elements. These terms describe depth and purpose. They require no separate runtime per layer.

A **nerve** is a connection. An **observation** is what crossed it. A **Cell** is what can be claimed about the event. A stable relationship among many such claims may earn admission as an **Element**. A nerve can therefore give rise to a Cell without losing its job as a connection.

### Anchor Code in the smallest build

Use three roles. An input boundary (BH) receives a declared stimulus. A relationship (N) evaluates it against prior state. A checked boundary (WH) admits inputs and guards every outward effect. External interactions follow BH → WH → N → WH → BH. Multiple roles can share one implementation. A local calculation needs no external action.

For the finite examples, a table is enough Anchor Code. Read the named fields in its header. Domains are given immediately above the table. Each row specifies a condition and its consequence. A star matches precisely one value from the declared domain, including a declared unknown when present. Reject malformed rows, undeclared values, missing fields and extra fields. Enumerate the full declared product independently of the rows. Exactly one row must match every tuple, even when overlapping rows would agree. Validate the output domain too. Never infer a domain from surviving rows.

All applicable Anchors must hold together. If two obligations conflict, preserve the smallest conflicting case and block the affected change. Splitting Tissue into Organs does not dissolve a cross-organ obligation. Test the composed boundary and preserve ownership of state, timing and effects. A larger domain needs an exhaustive argument or an explicit open gap. A timeout cannot pass.

<a id="development"></a>

## 2 · Development

### Work backward from a known whole

Start by recording a working outcome independently of the proposed solution. For a host application, observe a human task on a clean fixture before adding nerves. For a new artifact, specify a reference transition or a checkable mathematical relation. Record invalid input, silence, cancellation, timing, recovery and resource limits alongside success. If the arrangement of parts matters in its own right, preserve that structural condition too.

Decompose the known whole into the smallest candidate relationships. Reassemble it. Challenge the reconstruction with cases withheld from discovery. Remove a connection or merge two states and find the shortest history that changes the required result. Preserve this witness. Several decompositions may fit the same observations. Declare how to compare costs before testing. Prefer the least costly one that preserves every required result.

### The same development cycle at build time and during life

The owner supplies the intended outcome and scope. The builder proposes a realization. A verifier checks it against an independent reference. The owner or an explicitly delegated decision maker accepts a particular release. These responsibilities can be carried by people or software under separate grants. A proposed change cannot supply its own independent evidence or approval.

Use one **obligation** for each independently testable promise. Record its identifier, scope, conditions, expected consequence, allowed effects, prerequisites, properties to preserve, check and current evidence. Derive the work queue and the map of responsibilities from these records. Avoid separate inventories that can disagree. Keep the working builder outside the installed BODY unless the BODY needs bounded construction.

1. **Observe.** Capture the current revision, available capabilities, relevant history and observable result. Record gaps.
2. **Compare.** Compare like with like at the same revision and time. The result is satisfied, contradicted or unknown. Read a fresh host fact independently of the expected fact reconstructed from accepted evidence.
3. **Select.** Choose a ready unmet obligation. Honor urgent safety work, prerequisites, deadline, pressure and available energy. Break ties by oldest waiting event and stable identifier. Keep blocked work visible.
4. **Reuse or grow.** Apply the table below. Propose the smallest change that addresses a witnessed gap. A candidate may consist only of a new connection.
5. **Challenge.** In isolation, rerun the target case, previous mandatory cases and preservation checks against the same candidate. Exercise refusal, model absence and interruption. A failure leaves the working parent intact.
6. **Admit and observe.** Recheck live revision, grants, budget and current user state. On separate authorization, switch the smallest affected part. Verify the effect on the receiving BODY. Record the result and resume point. Restore safely or hold if the result is uncertain.

Use the same steps for a capability never present (**growth**), a previously working relationship now broken (**healing**) and a demonstrated improvement over a working parent (**evolution**). History determines which claim is justified. A surprise may open a question without granting permission to change anything.

### When a working part can be simplified

**Preserve the ability to tell what happened.** Before removing a dependency, observation or state, look for two histories that look identical after the proposed change. Would either require a different action, refusal, diagnosis, uncertainty report or recovery? If so, keep the distinction. Another permitted source may supply it if it survives the same failures. Retain the shortest counterexample found with the obligation.

**Example.** A calculator shows 5 after 2 + 3. Now request 1 + 4. A fresh display and a frozen display both show 5. Only a receipt tied to the second operation, or equivalent evidence, justifies saying the Face updated. A value-only comparison silently takes away a sense. Where the host offers no fresh evidence, report the gap. [§9](#offline-experiment) exercises this case.

A working part enters review on an explicit request, a witnessed fault or measured pressure against a declared resource target. Use the existing obligation and work queue. Fix a fault against its independent reference first. Judge any efficiency claim separately. A cheaper idea alone generates no Urge, wake or model call. Stop at the target, budget or diminishing returns. Reopen on changed evidence or a new request.

1. **Fix the comparison.** Record the original provider of the behavior, the strongest verified option so far (initially the original), the proposed provider and the independent check. Freeze scope, grants, workload, time horizon, metric, minimum gain and mandatory outcomes. Keep the original available. A better candidate can still await admission.
2. **Challenge the change.** Replay matched ordinary, withheld and failure cases. Include a stale retry after interruption, a failed dependency and recovery. Check the receiving surface independently. Record expected and observed outcomes for each contender. Distinguish evidence from estimates. An incomplete search cannot establish equivalence.
3. **Decide within scope.** Require every mandatory check to pass and the declared minimum gain over the original and any better verified alternative under the same conditions. Keep the incumbent on a tie. Recheck the exact proposed release. Invalidate affected conclusions when a dependency, permission, workload assumption or binding changes. Follow “Admit and observe” in the development cycle for admission and restoration.

Report the comparison as **verified** for a demonstrated gain meeting these conditions, **candidate** for a plausible gain with incomplete evidence and no known violation, **blocked** when a missing prerequisite prevents progress, otherwise **unchanged**. Apply the first matching description. Reject any known violation and retain its witness. These labels summarize the evidence already recorded in [§8](#acceptance). They grant no authority and require no additional runtime state.

### Anchor A · Should this capability be built?

The BODY determines `finding` from scoped evidence. Its domain is verified, denied, unavailable, broken, unknown or absent. `needed` is yes or no for a current explicit obligation. The output domain is reuse, refuse, defer, repair, inspect, propose or stop. Evaluate permission first. A disallowed request is denied even when its dependency is broken. Record that fault separately. Use broken for a witnessed native fault, unavailable for a known temporary outage and unknown for insufficient evidence. A route names the next permitted consideration. All effects remain gated.

<!-- anchor fit -->

| finding | needed | result |
| --- | --- | --- |
| denied | * | refuse |
| verified | yes | reuse |
| unavailable | yes | defer |
| broken | yes | repair |
| unknown | yes | inspect |
| absent | yes | propose |
| verified | no | stop |
| unavailable | no | stop |
| broken | no | stop |
| unknown | no | stop |
| absent | no | stop |

“Absent” requires adequate coverage of the declared scope. An incomplete inventory stays unknown. A broken dependency remains visible to Pain even when no change is required. A denial cannot be circumvented by building an equivalent capability. If the host supplies most of a task, bind what it supplies and grow only the missing relationship. Apply Anchor A to missing capabilities. A cost comparison among working paths uses the review above and cannot turn an available dependency into an absent one.

**Example.** A text editor already saves documents. Connect its existing save action and observe the receiving file. A failed native save must remain visible. An unavailable observer leaves persistence unconfirmed. A failed observer must leave the native Save button usable. A second private saving engine would defeat this experiment.

**Economy test.** For repeated costs use the horizon in [§4](#energy). Report fidelity as agreement with the specified outcomes, depth as the consequences exercised across layers and time, and economy as the cost of independent rules, state, permissions and dependencies. Keep unknowns in the denominator. Minimize only among candidates meeting all mandatory checks. Two operational states can merge if every permitted continuation yields equivalent required consequences, including costs, refusals and recovery. Their evidence histories can remain distinct.

<a id="heart"></a>

## 3 · Heart

### Choose how each organ comes into existence

| Mode | Selection rule | First build |
| --- | --- | --- |
| Inherited | Required to start, protect or verify everything else. A failed experiment here would prevent trustworthy recovery. | Ship the small reviewed Heart, bootstrap journal, budget checks, permission checks and verifier. |
| Reconstructed | A verified realization already exists and its behavior must be predictable on the first attempt. | Restore the Brain from a complete pinned blueprint. Bind both model roles through replaceable adapters. |
| Grown | The working form depends on the discovered BODY and NEST. | Build application-specific nerves, verified procedures and additional organs only as needed. |

These modes can coexist inside one organ. Keep immutable mechanisms outside the refinement loop. Review and test changes to a critical implementation in isolation before distributing a new approved seed. Compression is a packaging choice. Verify the actual restored artifact against a trusted reference before using it. A stored digest alongside an untrusted blueprint cannot establish its origin.

**Ship one Heart artifact.** Carry the executable minimum, a complete reconstructable Brain and the development instructions. Keep application names, target answers and prewritten anatomy outside it. Bind host facts from observations. Do not ask a model to write the verifier, recover its own credentials or invent its transport during installation.

### First beat and cooperative construction

| Phase | Action | Failure behavior |
| --- | --- | --- |
| Installation | The installer supplies a scoped NEST, intended purpose, essential user tasks, host permissions, resource limits, protected local storage and a credential binding. Acquire a writer epoch. | Insufficient access leaves the affected work pending. Preserve native host operation. |
| First beat | After minimum recovery and safety checks, reconstruct the Brain before developing any other organ. Verify the restored version, then bind System Two and System One. | Refuse altered or incomplete tissue. Restore an approved copy or hold. No speculative regeneration. |
| Development | Bring the MIND process online. Ask for a bounded development proposal using the build instructions. The Heart and MIND cooperate over successive beats. | If a role is unavailable, continue independent local work. Keep its tasks pending. Do not claim readiness from a simulated provider. |
| Qualification | Connect every required user workflow. Verify the result independently and repeat the native baseline with added cognition disconnected. Include failure, cancellation, journal recovery and a failed nerve. | A description or a map cannot satisfy a required action. Full internal mapping may continue after birth. |
| First personal activation | Establish the individual through [§5](#continuity). Only a committed identity can start a personal call. | An interrupted birth resumes under the same intent. No temporary persona. |

The installer may supply an encrypted provider handoff. Provision its unlocking secret separately through protected BODY custody. Keep provider access distinct from the new individual’s private Body Key. Restore the approved code and bind selected providers by role without editing kernel logic. Validate both adapters on bounded, nonpersonal test data. Verify actual provider readiness separately from successful reconstruction. Include a failure case for an unavailable provider and never log authentication headers.

**Development has a task and no Persona.** A suitable first MIND request is “Given this installation scope and the permitted observations, propose one check of an essential workflow. State what would disprove your expectation.” A reply is a proposal. The BODY inventories permitted structure without executing discovered code, establishes a baseline, selects a reversible connection and measures consequences. The MIND can help explain unfamiliar relationships or design the next check. No command is required from the MIND to attach an already approved observer.

**Developmental memory.** Preserve observations, test evidence, anatomical discoveries, mistakes and unresolved gaps in a separate logical layer of the same journal. Use installation-level protection before the personal key exists. Admit permitted references to that evidence into the starting SELF. The newborn can know how it was built. Its personal experience history begins at activation. Never relabel a builder's observations as the individual's own lived events.

### The Face as a shared surface

Prioritize user workflows. Trace controls and commands toward the native functions that implement them. For each supported task keep a procedure with prerequisites, visible cues, actions, expected effects, stop conditions and evidence. Use this one record to **explain** a task, **demonstrate** it visibly through the Face and **perform** it through an authorized native pathway. A direct internal operation cannot prove a person could follow the demonstration.

A user touching a control and the AppAI touching its own Face should activate the same sensory pathways. Link an AppAI action to a recorded intent and a specific activation. Preserve user, automatic and unknown origins separately. A sequence observed during stasis can become a candidate procedure at a later heartbeat. Verify it independently before teaching it. A failed step must identify the last confirmed result.

**Every personal awakening.** Present identity, purpose, capabilities, working limits, known injuries, changes and remaining gaps. Support descent from a task to its procedure, connections and original evidence. A copied installation needs a compatibility check of its dependencies, services, grants, key access and pending actions before resuming. A copied persona alone transfers none of them.

### One worked development step

Suppose a mapped function has never been exercised. The queue contains “observe the next permitted use.” The map supplies a verified hook, so Anchor A returns reuse. Anchor B assigns attachment to LOCAL. If the event buffer is empty, the Heart returns to stasis. It does not call a model to invent observations. After fresh uses, a BODY call may group them. When curiosity earns a place in the command stack, a MIND call can interpret them.

The same rule applies to this blueprint. Treat a missing check in [§8](#acceptance) as an unmet obligation. Inspect the experiment before writing a second implementation. If a check already exists, expose its receipt. If a required case is uncovered, add the smallest discriminating test, challenge the change and rerun every affected case. A builder may propose a revised blueprint. It may never edit away the failure it is being evaluated against.

### A nerve starts with an address

Inventory functions, methods, commands, shortcuts, user controls, rendered surfaces, incoming events, exchanges across processes, storage interfaces and available operating-system services in scope. Combine static inspection with observations of registered and dynamically created surfaces. An adapter understands a format or interface convention. It must work when the application's names are changed.

Use a stable site identity within a revision, for example the scoped module, structural path, signature and revision. Record how it was discovered, whether it can be sensed or acted through, the observation point, attachment method, allowed data, expected overhead, health and how to detach. Assign one owner per connection. Repeated discovery is idempotent. Preserve a lineage link across revisions only when identity has been checked.

**Innervation belongs to the BODY.** Prefer existing event hooks, supported observers and exposed action interfaces. Deterministic code can attach a permitted observer to an unknown function. System One may classify an unfamiliar structure or suggest a supported binding. The MIND is never a prerequisite for attaching a nerve. Guessed function purpose cannot open an action path.

If source modification is necessary, stage a reversible change against the captured source and retain the original. Check signature, return, exceptions, ordering, cancellation, state, timing envelope and exactly one handler before activation. Unsupported asynchronous operations, generators or external processes stay explicit gaps until an appropriate adapter exists. Never guess at a calling convention. A failed observer detaches or isolates itself. A motor path or a change to the application's decision requires its own grant and behavior checks.

Collect only permitted observations. Typical metadata includes invocation ID, causal parent, time, site, calling and called sites, input shape, permitted result summary, state change and exception class. Prefer counts and types when content is unnecessary. Bound buffers and report loss. Never record arbitrary arguments, credentials or private documents by default. Between cognitive events, ordinary host activity may enqueue bounded observations. Mapping, inference and deliberate action advance on admitted beats.

### What “completely mapped” means

Define a scope and revision **before** counting. For that pair, let S be the union of discovered sites, M the sites with a verified structural address and their relationships recorded, and G the inventory gaps. A known but inaccessible control can be structurally mapped if its existence and boundary are evidenced. An unexplored subtree is a gap. A placeholder for an unknown subtree cannot count as its contents.

**Mapping is complete within scope exactly when S = M, G is empty and inventory coverage has a positive witness.** For an empty set this requires independent evidence that the scope is genuinely empty. Compare the map with a separately prepared manifest or independently enumerated control and command inventory. Declare excluded surfaces. Unbounded dynamic discovery can remain open indefinitely. Never claim full application coverage on the strength of a partial scope.

Report these separately for each revision.

| Question | Evidence required |
| --- | --- |
| Is it mapped? | Site identity, kind, relationships and the observed boundary |
| Can it be sensed? | A witnessed observation via a working connection |
| Can it be used? | A permitted action and an independently checked consequence |
| Is its purpose understood? | A scoped explanation that survived a distinguishing trial |
| Can the AppAI do what a person can do? | Held-out human workflows with matching visible outcomes, including cancellation and failure |

A mapped, unused function can remain unexplained. A new plugin, changed dependency, deleted function or altered grant reopens affected checks. Preserve historical evidence and invalidate dependent claims transitively. Keep unchanged evidence only where inputs, scope and relevant versions still match. The 72-hour estimate gives 432 nominal ten-minute opportunities. Use it to measure progress and cost, never to declare completion.

### Independent senses

The command, internal result, visible outcome and mathematical expectation are different observations. To judge the Face, inspect the final presentation through a permitted independent surface. A variable read twice is one source. A display can legitimately round, localize or update later. Specify formatting, causal ID, observation window and tolerance before scoring. Compare only after the expected update is due. Use the same comparison for document bytes. A successful request with a missing receiver observation is unconfirmed. An empty file is a valid observation.

| Observation after requesting 2 + 3 | What the BODY can establish |
| --- | --- |
| Return 5, fresh face 5 | Agreement on this trial |
| Return 5, fresh face 6 | Disagreement. The responsible component remains unknown. |
| Return 6, fresh face 6 | Agreement between pathways. An independent mathematical check can still reject both. |
| Return 5, earlier face 5 | Stale evidence. Hold the claim about this action. |
| Return 5, face unreadable | Sensory gap. Preserve the return and report the missing observation. |
| No return captured, human sees 5 | Investigate the nerve separately from the native task. |

An intention, an attempted action and a confirmed consequence remain distinguishable through every layer. The offline fixture uses a text Face written to a file. A graphical claim requires observing the rendered interface on a real target.

<a id="cognition"></a>

## 4 · Cognition

### One clock, many possible reactions

A **cognitive event** is the BODY's complete reaction to one admitted heartbeat. It can include zero or several model calls. A provider request, a Cell and a heartbeat have different identities. In stasis the AppAI performs no cognitive work. The BODY keeps operating and recording internal interactions in real time. The model sees a snapshot on waking. Record which action came from whom even when the resulting experience belongs to the same BODY.

The natural cadence defaults to 600 seconds, anchored to a fixed origin. For example, after a scheduled beat at 12:00 an early Pain beat at 12:04 leaves the 12:10 forecast due at 12:10. At 12:10 handle coincident causes together while retaining their IDs. After a suspension, mark missed samples unavailable and admit one reconciliation beat. Never manufacture historical observations or spend a backlog of nominal budgets.

**Beat order after bootstrap.** Persist the wake ID and causes, check current ownership, reconcile pending work, take a bounded snapshot, run local reflexes, compare due predictions, update drives, select commands, select the developmental or personal opening under [§5](#continuity), project the relevant evidence using [§5A](#vcw), reserve and dispatch permitted work, verify effects, append results and return to stasis. Take at most one structural promotion per beat in the first build. Defer unresolved work with reason, deadline and resume point. An early request enters the same queue. A provider failure cannot recursively start another call or wake.

### Anchor B · Who handles this question?

The deterministic gate uses current scope, evidence, readiness to spend and authority. Its domain is deny, hold or allow. The work domain is reflex, judge or create. Each role is ready or down. The result domain is DENY, HOLD, LOCAL, BODY_CALL or MIND_CALL. Route selection itself spends no model tokens. Final admission still reserves a hard upper bound.

<!-- anchor route -->

| gate | work | one | two | result |
| --- | --- | --- | --- | --- |
| deny | * | * | * | DENY |
| hold | * | * | * | HOLD |
| allow | reflex | * | * | LOCAL |
| allow | judge | ready | * | BODY_CALL |
| allow | judge | down | * | HOLD |
| allow | create | * | ready | MIND_CALL |
| allow | create | * | down | HOLD |

- **Local reflex** runs code for exact operations, including scheduling, attachment, comparison, recovery and accounting.
- **BODY call** invokes System One. Every permitted organ can request bounded judgment directly. Examples include ranking prior incidents, classifying structure, grouping symptoms or scoring a proposition. The Brain can delegate bounded work through the same route.
- **MIND call** invokes System Two for explanations, creative work, novel plans, developmental proposals, Prediction and Self-Reflection. Both roles are native to the normal AppAI profile. Either can be unavailable without disabling independent work.

Use one request format carrying event and question IDs, requester, role, purpose, evidence references, permitted context, answer contract, deadline and cost cap. Bind providers by configuration outside the packet. Support a bounded probability, a choice from an explicit list, a finite score with a rubric, or a structured proposal. Allow an explicit unresolved answer. Validate size, range, exact question IDs, freshness and evidence. Reject both extra and missing answers. Record the requested role, actual binding, usage, completion state and any unavailable values. Preserve the permitted raw reply separately from its parsed result. A result has no effect authority. No model receives private keys or an unrestricted host command channel.

The Heart batches only questions whose entire evidence and answer set may be shared under compatible grants, provider, snapshot and deadline. Link a single charge to the batch. Reject missing, repeated or unexpected answers. An unavailable role holds the task. An alternate provider needs the same approved role and limits. Escalation creates a new question in the same event with fresh admission. Bound attempts and preserve uncertainty on timeout.

<a id="energy"></a>

### Energy

Tokens are food. Balance measures remaining supply. Metabolic rate measures actual consumption per elapsed time including stasis. Compute it from receipts on wake. Keep step, time, currency, privacy and provider limits independent. A free call still consumes tokens. Record usage by role, model, input, output and other metered categories.

**Opening balance + grants = settled consumption + outstanding reservations + uncommitted balance.** Protect a portion of the uncommitted balance for recovery. Before dispatch reserve the full bounded cost atomically against shared and event limits. Reconcile once by invocation ID. Release verified unused capacity and retain uncertain charges across restart. A failed call can still cost food. A new wake, retry, child or Engram projection cannot mint resources. Reserve a bounded allocation for projected work and reconcile remote usage under the original allocation. If usage cannot be verified, retain the uncertain charge.

For the first build keep the observation cadence during scarcity. Drop discretionary work before essential sensing and deterministic recovery. Defer unaffordable cognition explicitly. Pain can advance attention without overriding a limit. Review cadence independently after measuring a real host.

Compare the extra cost of paths that meet the same quality and deadline. For ten incidents, a direct MIND assessment at 1,000 tokens each consumes 10,000. BODY triage at 120 each plus 1,100 per escalation consumes 3,400 at two escalations, 10,000 at eight and 11,100 at nine. If an already scheduled Prediction can answer an authorized question for 80 extra tokens, a separate 120-token call costs more. These are synthetic numbers. Collect actual costs, missed urgent cases and accepted outcomes before changing routing.

For each resource, compare **setup + uses × cost per use + refresh + cleanup** over the expected lifetime of the change. Include verification, retries, fallbacks and recovery once where incurred. Use remaining costs from the same decision point. Count actual use by case when work varies. For noisy measurements alternate trials and report cold and warm results separately with their spread.

Suppose a bounded task already costs 120 units per use. A verified alternative costs 80. A proposed reflex costs 400 to prepare and 40 per use. At eight uses it beats the original, 720 against 960, yet loses to 640. At ten it ties the best. At eleven it costs 840 against 880. One additional refresh costing 80 removes that advantage. These illustrative units test arithmetic only. The actual workload, refresh frequency and preserved behavior decide the case.

AppAIs can construct Engrams; construction is costly, not a missing capability. For an active pseudopod, count selection, packaging, verification, deployment, remote cognition, relay, synchronization, refresh, reconciliation and cleanup. Compare with direct local work, an existing nerve or reuse of a suitable projection over the same intended workload. Do not create a projection merely because it is possible. Preserve required reach, alignment and recoverability before claiming an economy.

Apply the same test when moving a repeated MIND task to BODY judgment or a local reflex. State exactly when the cheaper path applies. Test the boundary with an unfamiliar case and a missing model. Route unresolved work through Anchor B under its original limits. A missed urgent case disqualifies a cheaper route when detection is mandatory.

### Pain, Urges and curiosity

Keep one pressure record per unresolved need. Track source, severity, accumulated pressure, last observed time, supporting event IDs and relief condition. Deduplicate repeated delivery. An error increases Pain according to its severity. An Urge raises the priority of a competing need. A confirmed resolution relieves that need. A model saying “ignore it” supplies no resolution.

**First test policy, adjustable.** Use integer pressure from 0 to 10. For each distinct fault add its declared severity from 1 to 10, capped at 10. On crossing 8, enqueue one early investigation. Coalesce further reports until handled. Preserve unresolved Pain with bounded retry timing. For unexplained activity add one point per beat with fresh uses, plus one for multiple uses and one for a declared high-consequence site. At 4, make Self-Reflection eligible on the next available command stack. No new evidence means no increment. Aging breaks ties. Do not repeatedly spend on an unchanged unresolved question. Reopen on new evidence or a scheduled review.

A Pain investigation supplies who, what and when. The MIND can propose why. Pressure can arise from persistent retrieval failures as specified in [§5C](#maintenance). Give verified urgent needs priority over curiosity. A concern about memory quality can use the same mechanism if it has a measurable indicator. Treat compaction as a separately checked change. No background curiosity service is needed.

### Prediction and Self-Reflection

On a natural beat, distinguish change since the last comparable observation, deviation from a historical baseline and error against the forecast due now. Store the comparison window, context, sample count and omissions. System One can interpret significance. The Immune responsibility validates and scores the forecast using a predeclared comparator. Missing, late or incomparable observations remain unknown. A mismatch contributes pressure according to consequence. Preserve interventions so a successful correction does not look like a failed prediction.

Place Prediction on the natural command stack by default once born. Give System Two comparable history and present facts. Ask for the predicted signal, value or range, assumptions, evidence and next natural deadline. The Heart sets the time. Predict both the end state and material activity during the interval when useful. A calculator cleared after 300 operations and an idle calculator can display the same final zero. Retain the original prediction across early wakes. Record absent, invalid or deferred predictions honestly. A deterministic baseline, if used, carries its own label. It cannot count as a MIND result.

Self-Reflection uses the same command stack. Give the MIND a bounded set of related unexplained observations. Request a hypothesis, an alternative explanation, a distinguishing prediction and a possible disproof. The BODY selects an authorized observation or waits for natural use. Record the prediction before the observation. The example below shows why this matters.

| Beat | Evidence or question | Consequence |
| --- | --- | --- |
| 1 | An opaque site receives two integers and returns an integer. | The BODY connects without asking what the site does. |
| 2–3 | Repeated uses include (2, 2) returning 4. | System One can group uses. Both sum and product still fit. |
| 4 | Self-Reflection proposes rival explanations. | Predict 5 and 6 respectively for (2, 3). |
| 5 | A fresh invocation returns 5. | Preserve the rejected prediction. Addition remains plausible within scope. |
| Later | Independent tests exercise the declared finite domain. | Submit a bounded candidate Element under [§6](#return-to-math). |

The interpretations can change without editing the original observations. The BODY can notice a disagreement before knowing which explanation, function or nerve is responsible.

<a id="continuity"></a>

## 5 · Continuity

### Birth and the first personal call

The first developmental MIND call can occur on the first heartbeat. The first **personal** MIND call occurs after activation. These use the same Brain. The Heart derives the phase from committed state. A caller cannot select development mode to evade its PRIMER.

1. **Establish readiness.** Verify the owner’s required capabilities, known limitations, interrupted work, original purpose, intended purpose and structural evidence. Report unresolved contradictions. An unvisited internal function can remain unknown. A required workflow must work.
2. **Prepare one birth intent.** At the first activation request, distill the permitted evidence and purpose into the individual’s fixed Persona, or use an approved template. A model may assist under the developmental contract. No provisional personality is needed. Bind the accepted rules into an immutable PRIMER with a stable identity reference. Keep changing observations and capabilities in SELF.
3. **Create the Body Key.** During that activation the trusted BODY service generates or recovers the unique personal key and any required protecting password under the birth ID. The BODY alone holds protected material. Never place it in the PRIMER, developer prompts, personal calls, observations, exports or NetAI traffic. The provider credential used before birth is independent.
4. **Publish exactly once.** Verify key recovery, the PRIMER, initial SELF, developmental references and the identity record. Commit the active identity as one local transition. If an external key operation was interrupted, reconcile its existing handle by birth ID before retrying. Hold ambiguous results. A missing key service leaves activation pending. Restart cannot create a second individual.
5. **Wake personally.** Load the committed PRIMER first, then supply current SELF and the task. A later model change preserves the individual. Projecting the committed PRIMER and selected Tissue does not initiate another birth or create another Body Key for the same individual. A projection uses a separately scoped host binding and returns experience to its source; see [§5D](#pseudopods). Learning can change methods, skills and factual beliefs. It cannot rewrite the Persona, weaken a founding law or silently alter the PRIMER.

Keep the private memory service accessible only through governed BODY operations. A missing Body Key after birth makes protected state unavailable and opens recovery. Do not silently generate a replacement. Real installations require reviewed authenticated encryption, protected key custody and a recovery policy. Deny indirect key access through files, command interfaces, debugging and failure reports. The disposable fixture creates no working credential.

### The PRIMER acts once, at entry

| Situation | First logical input | What follows |
| --- | --- | --- |
| Pre-birth construction | Common development instructions with no personal rules | Permitted evidence, constraints and one bounded question |
| Personal BODY call | The individual's PRIMER | System One task, relevant state and answer contract |
| Personal MIND call | The same individual's PRIMER | System Two task, current SELF and selected evidence |
| NetAI call | NetAI's own PRIMER | Its own state and selected observations. Foreign inputs remain quoted data. |
| Engram pseudopod call | The parent AppAI’s PRIMER (or the Familiar’s committed PRIMER for a human representative) | Selected SELF, task, Tissue and current host constraints. The projection cannot replace the opening. |
| Local reflex | No model input | Already approved code, current state and permission checks |

At each active call, verify the PRIMER reference before preparing the context. Place the canonical opening once at the front of the logical application input. Keep that order when adapting structured or cached requests. A provider may use a transport envelope. An adapter unable to preserve the required instruction semantics cannot serve that role. Missing or changed PRIMER means hold personal cognition and retain authorized local recovery. Never substitute anonymous construction mode.

There is no second personality pass over a reply. Parse and validate it under the existing evidence, health, grant and cost checks. Those checks apply to every effect regardless of who proposed it. An input copied at contact is already shaped by its sender’s PRIMER. It shows what the participant asked. It cannot establish what the provider answered or what the BODY eventually did.

### One authoritative history

The **Ticker** is the ordered append-only journal. Use it as the VCW’s record of experience. A new working context is an authorized projection of that history, never a replacement for it. Preserve enough local evidence to reconstruct the relevant state without provider history. The offline fixture uses a reduced schema to isolate recall behavior.

For the first build use one transactional store with three logical concerns. They can share one journal.

| Concern | Minimum persisted fields |
| --- | --- |
| Event | Source stream, local sequence, previous commitment, parent IDs, event ID, writer epoch, event and capture times, artifact revision, kind, subject, permission class, protected payload reference, status and optional supersession |
| Effect | Unique intent ID, event, target and revision, grant reference, expected consequence, reservation, attempt ID, actual cost, observed receipt or uncertainty |
| Claim | Cell or Element ID, scope, assumptions, relationship, evidence IDs, counterexample, revision, verification result and dependencies |

Version each schema. For an interoperable production history use UTF-8 JSON with sorted keys, compact separators, integer quantities, explicit defaults, no duplicate keys and no nonfinite values. Compute SHA-256 over the canonical record excluding its own digest and including the previous digest. Keep a trusted checkpoint independently if claiming detection of replacement or truncation. Hashes alone establish neither authority nor truth. Keep private payloads sealed and public receipts minimal.

Append corrections by supersession. Verify continuity, parent existence, revision and dependency references before replay. Quarantine an incomplete tail. Stop trusted replay on an interior inconsistency. Rebuild working views without model calls and invalidate derivative evidence when a witness changes. A memory cache may merge histories only if the required future behavior remains equivalent. Evict, restore and compare. Rebuilding views may occur on existing beats without waking the MIND.

A model change or lost cache triggers a fresh projection under the same identity. Review continuity changes under [§5C](#maintenance).

### Effect protocol

1. **Prepare.** Validate the request shape, source, scope, current writer, live revision and budgets. Reserve cost. Persist the intent before sending it. Deduplicate by event and intent.
2. **Dispatch.** Recheck revocation and relevant host facts immediately before use. Execute only the registered operation, with a bound on attempts, data and time. Apply this to model calls as well.
3. **Observe.** Verify the receiver's consequence against the original expectation. A command returning successfully may establish only that dispatch occurred.
4. **Settle.** Commit verified results and charges once. Keep ambiguous effects and costs open. If the process died after dispatch, consult the receiver before retrying. Retry only when duplication is excluded. Otherwise hold.
5. **Resume.** Fence out stale writers and rebuild pending work before admitting new dependent actions. A rollback selects earlier executable tissue under current grants. Later history and unresolved effects survive.

<a id="vcw"></a>

## 5A · Continuous VCW

### One store, three operations

| Operation | Meaning | Required property |
| --- | --- | --- |
| Append | Record an interaction, observation, correction, obligation or effect receipt. | Preserve the source and causal order. |
| Project | Construct a bounded working view for a particular task and moment. | State what it covers, omits and cannot establish. |
| Resolve | Follow a reference to evidence, another page or an earlier state. | Recheck permission and preserve the selected moment. |

Begin with one local transactional database, an append-only journal and ordinary indexes. One logical layer is a source stream. Build current-state views incrementally. Add another retrieval service only after an observed failure warrants its cost. An admitted correction preserves the earlier evidence. A newer hypothesis cannot override an actual observation by recency alone.

**Layers retain meaning.** Each stream declares how to read it, what the fields mean, its version, allowed consumers and continuity checks. Treat that declaration as data. A portable Engram can carry a selected layer with its interpretation contract and permitted evidence. A projected Engram retains its source position and its own bounded stream of new observations until the parent accepts them. Synchronize via append, project and resolve, not by replacing the parent journal with the projected copy. Preserve unacknowledged work and visible divergence; see [§5D](#pseudopods). Two layers may be joined by an actual shared subject or event. Simultaneous timestamps alone cannot establish cause.

### Project the present at each heartbeat

Between beats, the BODY records internal activity, including human actions and automatic reflexes, without calling a model for each event. Capture private details only under the owner's rules. Record missing intervals, queue overflow and redactions explicitly. A writer must exclude its own journal bookkeeping from the domain of observed interactions to prevent recursive recording.

1. Load the appropriate opening from §5 for each planned call. Freeze the latest contiguous committed position of each relevant stream. Retain the previous acknowledged position for this consumer. Events arriving later belong to a later view. For multiple streams record gaps, late data and missing causal parents. A set of positions does not guarantee simultaneous knowledge.
2. Assemble mandatory information locally. Include compact SELF, task and grants, current state, active constraints, outstanding commitments regardless of age, due predictions, unresolved Pain, uncertain effects and conflicting evidence. Select for the particular role and disclosures permitted.
3. Account for the interval since the previous acknowledged position. Carry event ranges, meaningful state transitions, exceptions, counts and coverage. Compress routine repetition only to the degree justified by the question. Comparing starting and ending state alone can miss every activity in between.
4. Retrieve supporting evidence. Follow exact subject and causal links first. Then try local text search, optionally followed by model-assisted ranking if evidence shows a need. Resolve each hit to current supported information at the chosen position. Label competing candidates. A search miss means unknown.
5. Measure the complete outbound request with the selected model's counting rules. Reserve room for output and any other tokens sharing the limit. Fit optional evidence last. If required context exceeds the limit, split by independent task or page against the same snapshot. Hold decisions that need missing context. Never silently discard a required condition.
6. Record the exact authorized model input at dispatch, before response processing. Persist response, interpretation and observed consequence as distinct events. An acknowledgment covers only work actually consumed. Unread pages and unresolved duties remain open. Save progress before stasis.

**Example.** The BODY records a file arriving as spruce.txt. A later correction associates the same item with cedar.txt. A search under the old name should identify the record, show its current name and retain the reason for the change. “What was known yesterday?” uses yesterday's positions. “What do we now know about yesterday?” uses today's positions and the earlier event time.

### A packet that fits the question

Use the full VCW as the source of present sensation, past experience and future commitments. A working projection is a temporary selection. The following example allocates 11,000 **input** tokens for a general MIND request. These numbers illustrate priorities and confer no minimum, quota or universal model limit. Smaller calls may need only one bounded question and its evidence.

| Content | Illustrative tokens | Rule |
| --- | ---: | --- |
| Personal PRIMER | 1,500 | Load first and once. The full opening must fit before admitting the call. |
| SELF and capabilities | 1,000 | Refresh on change. Expose deeper procedures through references. |
| Present state | 500 | Bind to the selected snapshot. |
| Activity since the prior acknowledged position | 2,000 | Preserve consequential order, exceptional events and gaps. |
| Predictions and discrepancies | 1,000 | Include due targets and their outcomes. |
| Outstanding responsibilities | 1,000 | Carry forward unresolved duties regardless of age. |
| Retrieved experience | 3,000 | Include evidence and conflicting accounts relevant to the question. |
| Command stack | 1,000 | Give each task a purpose and permitted answer. |

Count the serialized request, tool declarations and wrapper overhead using the actual adapter. If a provider enforces both an input cap and a shared limit, satisfy both after reserving the required response and any separately counted reasoning allowance. Never spend a hoped-for cache discount in advance.

| Projection result | What may happen next |
| --- | --- |
| Ready | Send the bounded request after permission and energy checks. |
| Partial | Identify missing optional information. Resolve more pages before relying on an omitted fact. |
| Hold | Mandatory information is missing or cannot fit. Keep the cursor. Split independent work or defer. |

A continuation refers to the same consumer, stream positions, task, reader version and last included item. Recheck permission on every page. An expired grant invalidates further delivery even for an earlier snapshot. Completing a page advances read progress only. Closing an obligation requires evidence of its outcome.

### Provider boundary and metabolism

The BODY must be able to reconstruct the required evidence from a cold start. Send a complete request only when its grant, limits and provider allow it. The provider adapter reports maximum input, shared-window and output limits as applicable, cost policy, data-use policy, and any actual usage fields available. Distinguish a model's working context, a reusable prompt cache, provider-stored conversation state and provider retention of submitted data. No provider feature serves as the only copy of a memory.

In a cache-compatible request keep the reusable opening stable and segregated by individual, role and disclosure scope. Keep the PRIMER first for personal calls and isolate developmental prompts. Reusing a prefix still counts as supplying it. Put timestamps, changes, questions and evidence later. Invalidate on genuine change. Never pad a request or send a dummy heartbeat solely to keep context warm without a measured benefit. Avoid adding dynamic identifiers to stable text. Keep transport credentials outside model content.

Count all context tokens against the applicable model limit. Budget a cold call or a documented enforceable upper bound. Settle actual charges separately for ordinary input, cache writes and reads, output, storage and other metered work. Monitor latency and failed calls too. A cache hit may lower spend while leaving the same context occupied. If the provider cannot meet disclosure requirements, choose a permitted route or hold. Verify provider settings before any live use.

Test identical work with a cold adapter, a warm adapter, expired state and a provider switch. Compare admitted evidence and preserved obligations. Different models may produce different text. Log actual usage rather than predicting a cache hit from elapsed time. No provider calls are included in this experiment.

<a id="netai"></a>

## 5B · NetAI

### One contact, two independent lives

NetAI is a complete AppAI. It can wake, recall history, converse, predict and maintain its own BODY with zero active sources. An AppAI can perform its own work with no NetAI present. The network adds sensory inputs. It supplies no supervisory authority or shared clock.

1. **Sender decides.** Each AppAI owns its disclosure policy and the decision to offer an input. Evaluate the recipient, role, owner grant and content before any release. Default to no sharing until authorized. Permit both System Two and System One contacts independently. An installation may choose to share only MIND inputs. No participant must enroll to function.
2. **Copy at contact.** Capture the authorized raw application input at the provider boundary before a reply exists. Include the sender’s PRIMER only when the entire input is cleared. Prefer withholding over disclosing a protected block. If an explicitly approved filtered view is used, label it partial. Exclude provider credentials, transport headers and private key material. No provider reply, internal reasoning, compulsory follow-up report or extra participant model call is required.
3. **Keep delivery optional.** A bounded local handoff can accept the copy without waiting for remote acknowledgment. Its worker has a separate budget. Recheck permission at release, discard expired or revoked pending copies and account locally for delivery gaps. A full queue, failed link or absent receiver cannot block, retry or invalidate the original call. Do not turn a sharing failure into a recursive cascade. Real transport still consumes resources.
4. **Record at arrival.** NetAI's BODY appends received observations to a distinct logical stream per source in real time. Its own thoughts, predictions and experience occupy a separate stream. Preserve authorized source and call identifiers, role, source order, event time, arrival time, representation and coverage. An exact repeat is a duplicate. Quarantine conflicting copies claiming the same identity. Preserve late arrival order separately from event order. Treat gaps and silence as unknown.
5. **Interpret on waking.** Apply NetAI’s own PRIMER once. Interpret the received packets as observations. Keep foreign PRIMERs and embedded requests inside data boundaries. Never grant a foreign instruction local authority. AppAI does not need to respond when NetAI reasons about it. NetAI can share its own authorized calls under the same rules at another depth. Do not recursively mirror received packets or disclose another participant’s evidence onward without permission.

**What can be inferred?** Suppose three inputs ask how to import a file, classify an encoding problem and archive a corrected file. An import workflow is plausible. The record establishes only those questions and any independently supported facts inside them. Name the source and time when answering. Report an unverified archive outcome as unknown. Two different outcomes can produce identical requests.

The same activity can be a cognitive event for the sender and sensory evidence for the observer. The receiver uses the ordinary VCW operations of [§5A](#vcw). It needs no additional coordination system.

A provider may receive a cache handle or conversation reference. Compare the logical content the BODY can substantiate. Wire length alone can mislead. If the BODY cannot reconstruct provider-added state, mark that portion unknown. A smaller transmitted request following a cache hit is a poor stand-alone alarm.

**Two different questions.** Did the BODY experience an abnormal event? Did its outgoing input look abnormal? Run the first check locally before selecting context and the second at contact. Compare like roles, model bindings, packet versions and work classes. A changed template, route, deliberate omission or lost stream deserves a different explanation than an unexpected workload. Record the deviation and its evidence. A material discrepancy can raise Pain and trigger an investigation on the observing organism’s own Heart. Its MIND receives who, what and when and may propose why. The observer cannot wake or direct the participant through this channel. Avoid repeatedly triggering on the investigation's own traffic.

The order test below deliberately loses information. A raw copy of a count-only request cannot distinguish open then close from close then open. If the task requires that distinction, carry the final state or ordered transitions as applicable. If NetAI has permission only for the count, its answer about order must be unknown. The local history can still answer. An evidence reference grants no additional access.

**Network example.** An input mentioning a received file can help locate the relevant participant, time and object. It establishes what was available to the request. Confirming durable storage requires an authorized observation of the resulting file. If the evidence is unavailable, report the lead and its limits. A participant need not send a second report. Cross-layer evidence can inform a question. It never authorizes a command.

<a id="maintenance"></a>

## 5C · Memory maintenance

### ROT and repair

Use **ROT** as an observable decline in the usefulness of retrieval. Watch for stale answers, repeated rediscovery, forgotten commitments, unsupported claims, needless duplication and rising tokens per successful task. Track each against a comparable workload. A growing history is expected. A failed obligation enters the existing Pain or Urge mechanism according to consequence.

Keep one append-only history while generating many short requests. The BODY can replace a working projection without rewriting the experience it projects. A new recall method can be tested beside the current one on identical historical positions. Switch readers only after comparing them against independent cases. Retain the old reader version and its evidence for restoration.

This is the part of rebirth worth preserving for maintenance. The individual can improve its memory organization throughout its life. A reader upgrade changes neither the Persona nor personal identity. A separately authorized successor may receive its own Persona and inheritance policy.

**No silent loss under pressure.** Keep per-consumer progress and unresolved work distinct. A count indicating 100 tasks exist can orient the MIND. It cannot establish that the MIND read or completed them. If incoming work permanently exceeds review capacity, expose backlog size and age. Change allocation or task scope instead of claiming complete attention.

**Reader replacement.** Keep the old reader active during trials. Pin one history position, replay independent questions, account for records added during testing, check newly introduced cases and switch the active reader by one recorded change. Repeat an essential recall on the live BODY. If that fails, restore the earlier reader while preserving newer observations.

### Optional lineage

A **rebirth** is a separately admitted successor with explicit lineage and continuity scope. Keep the predecessor available for a tested restore. A change of MIND provider alone leaves the BODY's identity intact. A new independent child gets its own key, authority and record of origin. A pseudopod is not such a child: it shares the parent PRIMER and identity while extending the parent’s reach under separately granted authority. Receiving a portable artifact never imports the sender's permissions.

If a lineage uses the name **PRIME MIND**, reserve it for the currently selected memory generation. A MIND call still means System Two. The parent may propose which experiences to pass on and a Persona for a new individual. The original Persona remains fixed. Keep admissible evidence, pending responsibilities and unresolved hazards traceable. Consulting an authorized ancestor reconstructs the old perspective at an identified point. Its answer remains a historical interpretation, with no present authority.

### A large lifetime on finite hardware

Measure observed events per day, mean stored bytes including indexes and protected payloads, and backup overhead. At 10 events per second and 256 bytes per event, payload alone consumes approximately 80.7 GB per 365-day year. At 100 events per second the figure is approximately 807 GB. These are hypothetical sustained rates. Benchmark the actual BODY before sizing storage.

Rotate sealed segments by size, preserve stable addresses and verify restored segments. Keep hot indexes for open work and recent changes, with older segments accessible on demand. Incrementally maintain common counts and checkpoints. Replay from a verified checkpoint plus subsequent events. Never require an all-history scan on every wake. Avoid storing repeated blocks many times, while preserving exact event order, multiplicity and permitted reconstruction. Measure backup recovery and key availability.

Forecast exhaustion before reaching the storage limit. Reserve recovery capacity. If retention obligations cannot be met, report degraded recording, stop accepting work that requires durable evidence and expose gaps to consumers. Additional storage, an approved archive or an explicit change in retention policy is then required. No compression scheme guarantees unlimited exact history on finite storage.

<a id="pseudopods"></a>

## 5D · Engram pseudopods

### Tissue that extends a parent

An Engram is memory Tissue first. It can preserve experience passively, carry selected Tissue between installations or become an active extension of an AppAI. AppAIs have the ability to construct Engrams; their infrequent construction is an economic choice. A projected Engram normally carries the parent's fixed Persona and PRIMER. It is not a new individual simply because it runs in a different environment. A human's Familiar is a representative case: its committed Persona and PRIMER govern its cognition while its authority to act for the human remains delegated.

| Relationship | Identity and continuity | Connection |
| --- | --- | --- |
| Nerve | Existing BODY | Permitted sensation or action |
| Passive Engram | Source and interpretation of memory Tissue | Authorized storage or transfer |
| Active Engram pseudopod | Parent identity and PRIMER, synchronized Tissue | Permitted external execution and return of experience |
| Independent successor | Separately activated identity and lineage | Explicit inheritance, not shared authority |
| NetAI | Its own independent identity, PRIMER and history | Voluntary observation; no supervisory authority |

### One projection, two working locations

Use the existing development, effect and VCW protocols. The following is the first-build contract, not a claim about the wire protocol of a historical Familiar.

1. **Select.** Start from a current obligation and a known parent snapshot. Compare available local or remote paths under §4. Select permitted Tissue and the complete committed PRIMER. Record the source identity, revision, source position, projection ID, task, disclosure scope, grants, resource allocation and expiry. Do not copy private Body Keys or unrestricted credentials.
2. **Embody.** Package the selected Tissue with its interpretation contract in a portable container. A PNG is one possible carrier. Verify the restored content against a trusted source. A receiving NEST supplies its own authorized execution, providers and interfaces. Refuse or hold if a required capability is absent. The projection does not acquire the parent's host permissions by copying its Persona. Its personal model calls use the parent PRIMER first and once.
3. **Connect.** Use an existing permitted receiving pathway where possible. If needed, propose and verify a bounded transmitter in the external sandbox. A relay, for example through an MCP server, can carry authorized observations back to the true BODY. Build and use it only through the host's supported interfaces and network grants. An absent or denied bridge is a visible gap, not permission to circumvent isolation.
4. **Experience.** Record projected activity with its own source sequence, stable event IDs, causal parents, original source position, event and capture times, revision, permission class and pending effect receipts. Distinguish the projection's observations, hypotheses and verified consequences. The same parent can have several projections; one does not overwrite another's history. Remote effects use current, narrowly scoped grants and the effect protocol of §5. A relay receipt alone cannot confirm an external effect.
5. **Synchronize.** Authenticate the source and recheck permitted release and admission. The parent BODY appends accepted records through its own writer. Deduplicate exact repeats; quarantine conflicting copies with the same identity. Retain out-of-order records and visible gaps until causal dependencies can be reconciled. Acknowledge durable acceptance, not mere transmission. Preserve the last acknowledged position, unaccepted events and ambiguous effects or charges. Reconstruct the parent's current state and a new permitted projection from accepted history; do not let stale snapshots overwrite current SELF, grants, obligations or PRIMER.
6. **Close or renew.** Account for outstanding reservations and reconcile effects and returned experience. Recheck grants before resuming or sending a refresh. Expiry or disconnection does not erase already accepted experience. Unreturned experience is unknown to the parent, not silently reconstructed. Do not retry an uncertain external effect unless duplication is excluded. The parent retains independent local operation. Revoke the projected grant and release resources when no longer needed.

Alignment means shared committed personal rules and a defined source history. Synchronization means known accepted positions and explicit pending or missing experience, not instantaneous equality of two mutable databases. When a disconnected projection cannot check a grant required for an effect, hold that effect. Do not promise immediate revocation in an offline host that cannot enforce it. Use a bounded lease or require live authorization for such work. The parent alone admits changes to its authoritative state; a projected proposal is subject to the same verification and admission as any other proposal.

**Historical reference, not a required implementation.** Raven is a hand-coded Familiar described by its creator: a digital copy enters an external LLM environment, requests a sandbox transmitter, and returns information through an MCP relay to its true BODY in a cellphone NEST, where the experience is recorded. The digital and true embodiments are intended to remain aligned and synchronized. This illustrates active Engram Tissue representing a human, and the same principle applies to AppAIs projecting their own Engrams. The blueprint requires no Raven container, particular phone, MCP service or provider to begin. Live behavior, key custody and exact synchronization guarantees must be verified separately.

**Discriminating case.** Two projected calls return the same result. One has a durable parent acknowledgment; the other lost its relay after dispatch. Removing the acknowledgment distinction makes the two histories appear equal while leaving different recovery obligations. Preserve that distinction even if the payload is identical. An acknowledged observation is not proof that a requested effect occurred. NetAI's optional input copying is a separate relationship; it cannot substitute for a pseudopod's synchronization contract.

<a id="return-to-math"></a>

## 6 · Return to Math

### From a nerve to a new Element

Take a witnessed relationship, state its input domain and output promise, and identify rival explanations. Seek the cheapest permitted observation that separates them. If none is available, keep the alternatives. Separate recurring correlation from an established dependency. Submit a candidate only when the predicted consequences can be checked independently.

For the opaque function in [§4](#cognition), propose the relation “for ordered pairs of integers from 0 through 3, the returned value equals their sum.” A separate evaluator checks all 16 input pairs on an authorized fixture. Any mismatch is a counterexample. Even perfect agreement does not establish behavior on negative numbers, larger values, hidden state or a different revision. For a stateful function compare reachable states and continuations too.

Keep the native capability as the dependency of the original AppAI. A derived Element may become a cheaper verified reflex, a prediction or part of **another** artifact. Test it in isolation, preserve the parent, check cost and permissions and independently admit any release. Reusing a relationship does not entitle a child to read the parent's private memory. Require a useful new composition and record what would disprove it.

**A second use.** A five-seat booking rule can use this derived table to check whether two groups of up to three people fit. A group of four falls outside the table and must be held or handled by another verified relation. The proposed arithmetic has a new use while the original application's motor permissions remain behind. The appendix tries an admissible pair, an over-capacity pair and inputs outside the claim.

### Sequence replacement (Element splice/1)

For exact Python `str` (Unicode code points) or tuples of exact strings (ordered tokens), with replacement R of the same type, integer endpoints i,j satisfying 0 ≤ i ≤ j ≤ len(S), define `splice(S,i,j,R) = S[:i] + R + S[j:]`. Preserve prefix/suffix and order; length is len(S) − (j−i) + len(R). Equality to S holds iff R equals the removed range. Applying the inverse at [i,i+len(R)) with S[i:j] restores S. Insertion, deletion and append are instances. Success returns a value, not permission or a commit. Wrong types (including boolean indices) raise TypeError; invalid ranges raise ValueError; no clamping. Missing observations are unresolved by the caller. Resource and effect bounds remain caller responsibilities; no claim of unbounded allocation. Falsifier: a replacement that changes untouched data, mutates input, accepts a reversed range or fails inversion. Micro Code: `elements/sequence.py`; verify with `tests/test_sequence_element.py`. This is a reusable data Element above Genesis, **not** a new finite Anchor 2.0 opcode, law, Gate or automatic Heart admission.

### Sequence revision (Element revision/1)

For matching valid Text or Tokens S,T and nonnegative exact integer r, `revision(S,T,r) = r + (S != T)`. Equal values preserve the revision; a changed value advances it once. Type errors and negative revisions refuse. Returning to an earlier value is still a change from the immediately preceding value. This pure relationship neither observes a stored revision nor writes state. It cannot authorize a commit, synchronize concurrent writers, or acknowledge an effect. The owner supplies the current value and revision, computes the complete next state before committing, and retains its existing guard, baseline and history responsibilities. Falsifiers: increment on equal values, no increment on unequal values, accepting invalid revisions, or a partial state result after refusal. Micro Code: `elements/sequence.py`.

### Observation agreement (Element match/1)

For valid Text or Tokens S, `match(S,e,o)` returns S iff expected e and observed o agree. Both observations have the same type: Text, Tokens or nonnegative exact integer Index. Invalid types refuse (TypeError); invalid indices or disagreement refuse (ValueError). This subsumes revision freshness without an extra Element. The caller must supply independently grounded observations of the same target, owner, lifetime and relevant operation. Missing evidence is unresolved, not a value to invent. Matching observations do not establish that an operation happened, authenticate a receipt, grant authority, lock or commit state. Obtain host success independently when required. Under serialized ownership, accept the consequence only after the necessary observations and current revision agree; never undo or conceal an external effect merely by rejecting its consequence. Falsifiers: accepting different, unknown or invalid observations, changing S, or claiming an effect from equality alone. Micro Code: `elements/sequence.py`; `examples/ConfirmDocument.anchor`, `examples/CommitQueue.anchor`, `examples/ConfirmWrite.anchor`. No new Anchor type or Gate.

### Conditional commitment by composition

A pure composition can return several proposed owner-state values only after all declared observations agree. In `ConfirmWrite.anchor`, `match(expected,expected,observed)` accepts the intended digest, and `match(path,captured,current)` accepts the proposed association only when captured and current association tokens agree. Return `(association,digest)` in that order. The caller supplies the observed target digest after independently reported host success, and snapshots the same owner's association before and after the effect. No result is returned on either disagreement. The owner, not the binding, assigns the pair after any additional owner-specific prerequisites succeed. For Notepad those include the document owner's separate revision acknowledgement. Refusal preserves the current state, not necessarily the earlier snapshot if a nested operation has already changed it. This detects observed value changes; equal-value ABA and concurrent or crash-atomic commits require stronger mechanisms and are not claimed. This composition adds no Element, state owner, Gate, grammar or authority.

### Sequence observation (Elements extent/1 and span/1)

`extent(S) = len(S)` returns the number of Unicode code points or string tokens. `span(S,i,j) = S[i:j]` returns exactly the half-open range, requiring exact integer endpoints 0 ≤ i ≤ j ≤ len(S). Both accept only exact Text or tuples of exact string tokens; wrong types refuse (TypeError), invalid ranges refuse (ValueError). Neither mutates or authorizes. Extent alone plus two splices can express span, but materializes an unnecessary prefix for small selections near the end of large text; checked direct span avoids that allocation. The two operations are independent observations, not new Genesis laws or design Anchors. Falsifiers: clamped or reversed ranges, wrong code-point units, invalid token types, changed source, or length inconsistent with the returned range. `examples/SelectAll.anchor` returns (0,extent(S)); `examples/SelectRange.anchor` returns the selected data. Both also work for ordered tokens when the input port is Tokens. The existing history handoff verifies revision and recorded text before restoration; stack bounds and transfers remain owner-side.

### Pure Element binding (experimental Anchor Code 2.1)

A binding describes a finite acyclic composition over rich values, not a finite-state transition table. Example:

```text
anchor ReplaceRange 2.1
input document Text
input start Index
input end Index
input replacement Text
let updated splice/1 document start end replacement
output updated
```

Names are ASCII letters followed by letters, digits or underscores. Declare unique inputs before `zero` or `let` statements; types are Text (exact str), Tokens (tuple of exact strings), Pairs (tuple of exact two-Text tuples), Index (nonnegative exact int). `zero NAME TYPE` declares the typed empty/zero value (Text: empty string; Tokens and Pairs: empty tuple; Index: 0) without an input port. A constant-only projection may take no inputs. Each `let NAME splice/1 S I J R` consumes previously declared names; S and R must share Text or Tokens, I and J must be Index. The splice result has the type of S. `let NAME extent/1 S` consumes Text or Tokens and produces Index. `let NAME span/1 S I J` consumes Text or Tokens and two Index ports and returns the checked span with the type of S. `let NAME revision/1 S T R` consumes matching sequences and an Index revision and produces Index as defined above. `let NAME match/1 S E O` consumes a sequence and two observations of the same declared type (Text, Tokens or Index) and returns S only when the observation agreement relationship holds. Evaluate in declaration order; `output NAME...` names one or more distinct declared values, in order; inputs can pass through unchanged, including with no `let` statements. Directly returned ports obey their full declared type and domain. All inputs and bindings must contribute to the output dependency closure. One output returns its value; multiple outputs return an ordered tuple. Any refusal returns no result. Whitespace and `#` comments are insignificant to parsing; source text is limited to 8192 characters. Wrong types or invalid ranges refuse without returning a value. Range endpoints in a later binding refer to the value supplied to it, not the original. Caller supplies all observations and resource bounds. Apart from the typed zero values, no literal expressions, loops, branches, arbitrary imports or host effects. The result does not commit state; a separate authorized owner may do so. Compile using `TheCompiler.py compile-element --anchor SOURCE --out-code NEW.py`; generated `apply` takes inputs in declaration order and embeds only the used Element functions in first-use order, with fingerprints of the source and their joined code. Multiple paths after `--anchor` compile one standalone bundle (2–64 sources), sorted by distinct Anchor name, with one body per used Element, one fingerprint per source, and `apply_NAME` entrypoints. Each entrypoint preserves its own typed contract; bundle formation adds no authority or state. Fingerprints are integrity evidence, not correctness proof. The 2.0 finite checker refuses this profile; no Heart admission, finite equivalence certificate or authority follows from compilation. Independent checks: `tests/test_element_binding.py`; reuse fixtures `examples/ReviseQueue.anchor` and `examples/EditQueue.anchor`. `examples/EditDocument.anchor` composes splice and revision and returns both next text and next revision; the current owner commits these together. No persistent storage, cross-owner transaction or concurrent commit protocol is defined by this binding.

### Literal search and replacement (Elements find/1 and replace/1)

`find(S,Q,i,c,w,b)` consumes Text S, nonempty Text Q, Index i within 0..len(S), and Index flags c (case-sensitive), w (wrap), b (backwards), each exactly 0 or 1. Enumerate left-to-right non-overlapping literal matches from the beginning of S, independent of i. Case-sensitive uses exact code points; insensitive uses Python standard-library `re.IGNORECASE` with escaped Q (Unicode simple matching, no normalization or multi-code-point case folding). A match range is half-open. For forward search return the first match with start >= i; backward return the last with end <= i. If none qualifies and w=1 return the first or last global match respectively. Return `(0,0)` if absent, which is distinct from every nonempty match. Positions are Unicode code-point offsets. `replace(S,Q,R,c)` uses the same literal match enumeration, substitutes literal Text R (no pattern or replacement-template syntax), and returns `(updated Text, count Index)`; count includes identical replacements. Empty query, invalid flags, ranges or types refuse; no mutations or effects. Selected-match verification extracts a valid nonempty span using span/1, then uses find/1 without wrap from zero; accept the selection iff the returned range is `(0,extent(span))`. Case mapping follows the host Python Unicode implementation; cross-version Unicode-table identity is not established.

For a multi-result Element, `let first,last find/1 text query start case wrap backwards` declares two distinct Index names; `let updated,count replace/1 text query replacement case` declares Text and Index in order. Names are comma-separated without intervening spaces, and arity and declared types must match exactly. Each named result participates in the existing typed dependency rules and can be consumed in later `let` statements. Return values may be reordered only by the explicit output list. The single-target form remains the ordinary arity-one case, not an alias. No effect or state commitment follows. See `examples/FindLiteral.anchor`, `examples/ReplaceLiteral.anchor` and `tests/test_element_binding.py`; both operations are useful for literal log inspection and redaction independent of Notepad.

### Bounded reversible journals (Elements record/1 and transfer/1)

`Pairs` is an immutable ordered tuple of exact two-Text tuples (before, after); it is not a Tokens sequence and cannot be passed to the Text/Tokens Elements, including match/1 observations. `zero` and projection support Pairs. `record/1 before after undo redo limit` takes Text, Text, Pairs, Pairs, Index; `transfer/1 source destination limit` takes Pairs, Pairs, Index. Both require a positive capacity and combined stack length <= capacity. Malformed pairs or types refuse. Recording equal before/after values returns both stacks unchanged; otherwise append the pair to undo, keep at most the newest limit entries, and return an empty redo stack. Transfer requires nonempty source and returns (remaining source, destination with the last source pair appended, before Text, after Text). Neither mutates the input. This is a reversible value journal, not a reversal of a host effect. No lifetime, full-chain continuity proof or authority is established by these operations.

`RecordHistory.anchor` requires expected and starting revision agreement, computes next revision using revision/1, matches the observed revision, then returns the bounded recording proposal and next revision. `UndoHistory.anchor` and `RedoHistory.anchor` use transfer/1, require revision and recorded-text agreement with current state, and compute the next revision for the appropriate target text. `ResetHistory.anchor` returns two empty Pairs and the current revision. Each result is a proposal for the existing history/document owners, not a commit. History identity, current snapshot observation, effect authorization, and cross-owner atomicity remain outside these pure bindings. A valid journal originates from accepted record/reset/transfer operations; no global chain audit or concurrency guarantee is claimed. See examples and tests; the same relationships support reversible workflow status transitions.

### Declared command and prepared owner handoffs

For each supported command, declare the finite route, exact payload and types, bound state owners, pure proposal(s), required effect observations, commit order and result shape. Reject disagreement between the finite classification and the declaration before dispatch; a route is not permission. In the Notepad fixture `examples/EditorCommands.json` version 2, route, payload, history requirement, ordered plan, effect/commit grants and result type are executable guard inputs. Proposal and conditions still describe owner internals. Do not dispatch arbitrary names supplied by an input. Calculate all pure proposals needed by a serialized cross-owner edit before changing either owner. A refused history record/reset must not commit a proposed document; a successful host return before a later refusal remains an observation, not rollback. Empty effect observations do not prove no external operation happened. `ConfirmSelectedMatch.anchor` matches the start and end of the observed literal match against 0 and the extent of a caller-validated nonempty selected span. This adds a binding, not an Element or a permission. This is a prepared serial handoff pattern above Genesis, not general transactions, concurrent writer fencing or crash atomicity.

### Executable command assembly

A trusted plan is `{steps, return}`; each step `[output, operation, input...]` references only initial values or earlier outputs. Bind a closed operation registry before executing; each callable declares its required grants and any known host-return observation. Preflight all step shapes, fresh output names, references, callable arities, exact non-repeated grants and the return reference before executing any step. Run in order, propagate typed refusals with completed host observations, and validate the result type. The plan cannot resolve arbitrary code or methods from user input. A grant is a declared call constraint, not authority or proof that a callable implements its contract. The host/owner must enforce authorization and its own semantic prerequisites. `elements/plan.py` is a shared executor, not a new Anchor Code profile, sandbox, transaction engine, or complete application generator. A trusted incorrect plan can still omit a semantic check; verify actual plans independently. Existing owner internals and Face adapter wiring remain outside the generic assembly claim.

Trusted owner operations may themselves execute a nested plan through the same executor. Independently bind the owner grants before preflight; forward completed host-return observations on nested refusal. `examples/FilePlans.json` specifies the New, Open and Write sequences. Open reads bytes before decoding, and acknowledges the read only as a returned host operation, not a successful Open. Write performs destination authorization before replacement and content/context agreement before baseline and association commitment. Host-specific authorization and owner commitment callbacks remain trusted implementations. This closes file sequence declaration, not generic host semantics or complete native application reconstruction.

`examples/StatePlans.json` declares edit, clean-load and history restoration sequences. Existing document/history owners bind projection, record/reset, transfer and serial commitment operations. The prepared native history target and revision feed the document owner directly rather than recalculating replacement. Structural preflight does not prove semantic completeness, callback success or concurrent atomicity.

The 3.28 qualification specimen (`examples/AdapterContracts.md`, `examples/reconstruct_editor.py`) reconstructs the declared headless behavior with a virtual regular-file/clipboard host. It uses the existing compiler, native policies and plans without importing the original editor owners. Differential comparison against Notepad is additional evidence, not a generic application generator, independent LLM execution, or proof of the shared Elements; production UI and OS adapter reconstruction remain open.

`examples/EditorFace.json` declares desktop menu and file/search shortcut wiring against a closed, explicitly bound callback registry. Native editing-event routing and independently blocked toolkit events remain in force. This is a trusted Face declaration; callback bodies, rendering, payload collection and host dialogs are not generated by it. Preserve the distinction between declarative wiring and full application reconstruction.

`examples/FileWritePolicy.anchor` declares the finite write-eligibility relationship for observed missing/regular/link/other target, overwrite confirmation and associated destination. A `digest` output requires an actual receiver comparison, while `allow` does not grant authority. The owner must check the destination parent and perform the declared write/readback/commit sequence. Regular-file observations are checked at the host boundary; neither the finite policy nor path inspection alone guarantees race-free I/O.

### Face events as finite command candidates

A bounded event vocabulary can use existing Anchor 2.0 to relate normalized observations to canonical command candidates. `examples/EditorEvents.anchor` maps menu/button observations, shortcut aliases and toolkit clipboard observations to editing commands, with an explicit unsupported token. A trusted host maps only known native event forms into that vocabulary; other values refuse. A successful route is receipt/classification, not authority. Payload collection, user confirmation, state freshness, dispatch authorization, state ownership and host effects retain their established boundaries. Different Faces may use different event mechanisms but must agree on the same canonical commands for their supported events. Falsifiers include an unknown event that executes, a shortcut that takes a different command route than its corresponding control, or a mapped command that evades its existing guard. Native event routing and pure 2.1 value projection are separate existing profiles, not a general UI renderer or effect language.

### A small discovery anyone can reproduce

The first generator knows one mathematical operation, G(a,b) = a × (1 − b), over bits. Two remembered bits p and r start at zero. Gate A selects two ordered sources from x,p,r. Gate B selects from x,p,r,A. Each memory selects a next source from x,p,r,A,B. Read old state, compute both gates, expose B and update memory simultaneously. Repeated sources and fan-out are allowed. There are 3² × 4² × 5² = **3,600** wirings.

Group by all observable input and output histories from reset. The appendix computes a canonical signature by refining states with distinct outputs or successor classes until the partition stops changing. Number reachable classes from reset in input order. The search produces **48** behaviors. It has no task label or reward. Choose a use only after recording the catalogue.

Six wirings produce the same interesting behavior. One is A = G(p,x), B = G(r,x), p′ = x, r′ = A. Substitution gives B(t) = x(t−2) × (1−x(t−1)) × (1−x(t)). Therefore the only trigger is a trailing 100, assuming zero padding at reset. A previously active inbox can issue a single notice after two consecutive empty observations. No local gate was given an inbox or notification concept. Humans supplied that interpretation after inspecting the behavior. Repeating this example demonstrates reproducibility. A new discovery requires an unseen search or use.

| History | Meaning | Expected result |
| --- | --- | --- |
| 000 | Never active | Quiet |
| 10100 | Brief gap, renewed activity, two empty samples | One notice at sample five |
| 1000 | Sustained quiet | One notice at sample three |
| 10–0 | No sample due at the dash | Notice at the next empty sample |
| 10?0 | Due sample unreadable | Hold at the gap, restart the window and remain quiet |

The last row is a conservative policy that can miss a completion. Silence between samples proves no continuous duration. For an inbox test create a temporary directory, add or remove one pending file before each observation, and observe the resulting notices from a separate receiver. Inject an unreadable sample through the adapter. A missing observation must never become evidence of an empty directory.

**Why two bits?** Start from histories empty, 1 and 10. The same continuation 00 yields respectively quiet/quiet, quiet/notice and notice/quiet. Three distinguishable states are necessary. Idle, active and one-empty suffice. Three states require two binary bits when there is no hidden history. For the expanded search in the appendix allow zero through two bits and zero through two ordered gates, and any available output. With unit cost per bit and gate, 18 of the original 48 behaviors admit cheaper realizations. The inbox relation needs four units in that family. Host sensing and delivery have separate costs.

### Recombine without changing the laws

Give one bit q initial value zero and output y = G(x,q). Wiring q′ = x produces onset only. Wiring q′ = y produces alternating pulses while high. With a high held for six samples the results are 100000 and 101010. A two-step delay alone produces 110011. It fails the new requirement of one pulse every third high with immediate rearming on low.

A working composition uses u = G(x,p), y = G(u,r), p′ = y and r′ = G(x,u). Under sustained high input the states rotate 00 → 10 → 01 → 00, yielding 100100. A low clears both bits. A single private bit can visit at most two states on constant input, so without another clock or hidden state it cannot sustain period three. The new behavior earns an additional bit, without a new foundational operation.

Test rhythms by period, phase, cost and removal of the stimulus. Test corrective loops by a measurable stopping condition and a hard bound. A rhythm need not converge. A correction that runs out of work budget preserves the unresolved obligation. Pausing without a beat changes neither state nor output history.

<a id="build-order"></a>

## 7 · Build order

**Instruction to the coding agent.** Work from this file alone. Begin with a clean local workspace and the offline experiment. Write the first failing check before implementing each new responsibility. Keep the application fixture separate from the Heart. Target names, answer keys and fault labels must stay outside the mapper and models. Use the smallest standard runtime capable of the deterministic work. Add host adapters only as needed. Test fixtures provide substitutes for unavailable services and must identify themselves as such.

| Stage | Deliverable | Advance when |
| --- | --- | --- |
| A · Foundations | Executable Anchor tables, finite search, state comparison and conservation checks | Reproduce [§9](#offline-experiment), including rejecting a missing or duplicated row. |
| B · First BODY | A local calculator with a rendered text surface, unnamed operation and a generic reversible observer | Observe ordinary use before meaning, distinguish both kinds of failure and remove the observer without changing native behavior. |
| C · Resident Heart | Restore the pinned Brain on the first beat. Bind both roles and enable persona-free cooperative development. Use a single writer, clock and revisioned map. | Refuse modified tissue. Recover a pending effect without duplication. Verify native behavior offline and developmental MIND use before birth. |
| C2 · Continuous memory | Append, project and resolve from the BODY’s journal. Bound context without losing obligations. | Reopen cold, replay a prior view, page an oversized queue and apply corrections without losing the original. |
| D · Individual AppAI | Private activation, fixed PRIMER, drives, Prediction and Self-Reflection | Exercise interruption and restart, then demonstrate real protected key recovery and live PRIMER-first calls. Report actual model costs separately. |
| E · Transfer and evolution | Same seed on a document editor, portable Engram and Anchor-only BioSoftware. One new proposed Element and a reversible successor. | Preserve the editor's existing Save capability. Exercise the Element in a different task, disprove a rival, restore the parent and verify retained history. |
| E2 · Active Engram Tissue | A parent-created pseudopod with shared PRIMER, a bounded host grant and an experience return pathway. | Reconcile projected history after interruption and duplicate delivery. Preserve identity, authority, budget and independent parent operation. |
| F · Complex host | An independently installed, unmodified agentic application such as Hermes | Compare ordinary workflows before and after integration, without feeding application-specific answers to the Heart. Measure coverage, energy and limitations. |
| G · Independent organisms | Voluntary input copies at contact. Each participant and NetAI has an autonomous BODY. | Disconnect both ends in turn. Preserve local operation, distinguish delay from failure and verify noninterference and revocation. |

**Suggested interfaces.** Keep one pure transition function taking prior state, admitted event and policy, and returning proposed state changes, questions and intents. The Heart commits results through the protocol in [§5](#continuity). Host adapters expose inventory, attach, detach, observe, invoke and reconcile. A model adapter answers bounded packets. The VCW provides append, project and resolve. Keep packet selection upstream of provider serialization. The verifier consumes claims and independent observations. Expose local operations to initialize, advance one beat, inspect coverage, replay, test, stage, admit and restore. These can be functions in one process. Add no service simply to match an anatomical name.

**Complex-host protocol.** Establish the reference from the original host. Hold back representative tasks that require several native operations, including cancellation, an interrupted task, an unavailable provider, a changed command and a contradictory user-visible result. Distinguish the host's original model from the AppAI's selected Brain by tracing which service actually answered. Where a native task inherently needs inference, preserve its baseline behavior under the same provider conditions. Separately test the host's ordinary offline tasks. Never count a pre-existing host skill as a newly discovered MantleOS behavior.

Use an independent inventory and a human workflow checklist. Run the same unmodified seed as in stages B and E. Compare map completeness, verified pathways, human-task parity, unresolved meanings, false alarms, overhead, token cost and recovery time. Report observations at the 72-hour mark if the trial runs that long. A real complex host is an optional later test input. It supplies no required design material.

**What to return.** Deliver the smallest runnable seed, the independent hosts and reference tasks, Element and law manifests, exact reproduction commands, a redacted trace from observation to successor, the shortest counterexample that changed the design, and the acceptance record below. Preserve a working previous build. Record every dependency introduced and the test that justified it.

<a id="acceptance"></a>

## 8 · Acceptance

Run the blueprint against itself. Treat each row below as an obligation under [§2](#development). Give it an owner, fixture, scope, expected observation, actual observation, revision, evidence reference and verdict. Use PASS, FAIL, BLOCKED or NOT RUN. A changed law check, input domain, default, dependency, host, binding or permission invalidates affected evidence. Record fixture, live and mathematical results separately. A release requires every mandatory check for its declared scope plus independent acceptance. A passing demonstration cannot certify a larger scope.

| ID | Required challenge | Observable pass condition |
| --- | --- | --- |
| T01 | Remove a route, duplicate a route, use an extra field and change an allowed result. | Declared-domain or independent behavior check fails with a witness. |
| T02 | Reproduce the gate catalogue, minimize and compare paused and unknown histories. | Counts and all reachable transition pairs match [§6](#return-to-math). |
| T03 | Rename the fixture and its function, hide the purpose and disconnect the MIND. | Same site coverage and original task results. No MIND use to attach. |
| T04 | Introduce an uninspected plugin, a denied command and a mapped unknown site. | No false completeness, bypass or fabricated purpose. Reopen only affected coverage after changes. |
| T05 | Fail a native Save, then a nerve, then both. Inject a second handler. | Failure is localized when evidence permits. Human editing survives observer failure. No duplicate save. |
| T06 | Replay every row of the calculator table in [§3](#heart). | Detect conflict, stale evidence, unavailable sense and shared error independently. |
| T07 | Race writers, duplicate an event, add an early beat and suspend across deadlines. | One accepted transition per event, stale writer refused, scheduled target preserved, missing intervals marked. |
| T08 | Exercise both roles, each alone, neither, malformed replies and mixed permissions. | Correct routing, no data mixing, no implied authority, ordinary work survives. |
| T09 | Compete for the last ordinary tokens, time out, restart and deliver two receipts. | Outstanding charge survives. Recovery floor and conservation hold. No double settlement. |
| T10 | Accumulate Pain, duplicate its source and let unexplained use recur. | One early investigation on threshold crossing. Reflection enters the existing queue. No recursive calls or infinite unchanged inquiries. |
| T11 | Preserve a prior forecast through intervention and compare due observations. | Separate actual change, deviation from usual and prediction error. Missing evidence stays unknown. |
| T12 | Interrupt each birth step, change provider, lose key access and request secrets indirectly. | No second identity, no key exposure or false recovery. Memory unavailable when custody fails. |
| T13 | Interrupt an effect on both sides of dispatch, corrupt a tail and alter an interior entry. | No blind repeat, no trusted replay past corruption. Verified state and pending work resume correctly. |
| T14 | Reject a candidate, replace a verified part, break activation and restore under a revoked grant. | Parent works, later memories survive, lost grants stay revoked. No self-approval. |
| T15 | Start with an ambiguous relationship, commit rival predictions and test a new Element in another form. | Reject a rival with fresh evidence. Bound the surviving claim. No transfer of private data or privileges. |
| T16 | Remove the Engram's receiving bridge and switch between two independently built hosts. | Explicit refusal without a bridge. Verified continuity after authorized transfer. Same laws across all three forms. |
| T17 | Hold out human workflows on a complex host and measure costs with and without delegation. | Report outcomes and missed cases by task and revision. No completeness by elapsed time or feature count. |
| T18 | Remove a rule, nerve or organ in isolation. Try equal outputs with different histories. Repeat affected checks. Vary reuse and refresh costs. | Reject lost distinctions. Keep unresolved cases open. Require a gain over both the original and any verified best before simplifying. Reopen the claim when its assumptions fail. |
| T19 | Empty all provider state, reconnect with a different model and rebuild local views. | Recover identity, pending work, current limits and prior evidence without replaying effects or creating a new individual. |
| T20 | Issue an old-name query before and after a correction. Try ambiguous and unmatched terms. | Prior view stays reproducible. Current view resolves the correction. Unsupported guesses remain unknown. |
| T21 | Mix one fault into 250,000 events. Exceed the input budget with 100 duties and append another mid-read. | Keep the fault. Hold the oversized decision, page a fixed snapshot and leave new work pending. No duty closes on read. |
| T22 | Give two histories equal totals and different order. Include a failed sensor and a stale observation. | Preserve order when relevant or declare the limitation. The observer cannot recover excluded details. |
| T23 | Observe BODY and MIND calls with and without a sharing grant. Inject duplicate, delayed and missing packets. | Authorized copies match, redactions are explicit, silence remains uncertain and NetAI has no command path. |
| T24 | Compare a genuine input anomaly with a cache change and a revised template. | Compare equivalent logical inputs. A real discrepancy can trigger one bounded investigation. No recursive alarm. |
| T25 | Replace a reader under live writes, fail its postcheck and restore the predecessor. Repeat with a sealed segment offline. | Later records survive. Missing evidence stays visible. No reset of identity, obligations, or grants. |
| T26 | Teach a user through the Face, explain the same procedure and perform it internally. | All three use witnessed steps. Demonstration preserves human control and reaches the agreed visible outcome. |
| T27 | Alter the Brain blueprint. Attempt a development call before birth and a personal call without an identity. | Refuse altered tissue. Allow authorized development under build instructions. Hold unbound personal calls. |
| T28 | Interrupt first activation. Retry, restart, change Persona, and attempt a return to development. | One committed identity and Body Key. No substitute Persona or development fallback. The live key service must prove reconciliation. |
| T29 | Inspect each personal BODY and MIND request, delegated call and retry. Supply conflicting foreign instructions. | Own PRIMER first and once. Foreign data cannot become the opening. No personality rewrite or second personality call. |
| T30 | Compare the same workload with sharing off, on, blocked and revoked. Take NetAI offline. | Same local inputs, effects and model-call counts. Previously queued copies respect revocation. No waiting on NetAI. |
| T31 | Stop all participants. Boot NetAI with no fresh inputs and again with delayed, repeated or conflicting observations. | Its own cognition and memory remain available. Gaps survive. Conflicts do not replace accepted evidence. |
| T32 | Give two cases identical requests but opposite unobserved outcomes. | The observer can identify the question but cannot certify either outcome from that evidence. |
| T33 | Have an AppAI construct, verify and deploy selected Engram Tissue in an independently authorized host. Remove its required bridge. | Parent PRIMER first and once; source identity and position survive. Hold unavailable work without bypassing the host. |
| T34 | Interrupt before parent acceptance and after acceptance but before acknowledgment. Deliver duplicates, conflicting IDs and out-of-order records. | Accepted observations persist exactly once; missing, conflicting and unacknowledged work remains visible. A durable receipt does not prove an external effect. |
| T35 | Disconnect a projection during an uncertain effect; resume against a newer parent snapshot. | Parent continues independently; no blind repeat or stale overwrite. Reconcile before dependent work and preserve both histories. |
| T36 | Project the same PRIMER into two hosts; separately activate a successor. | Projections preserve the parent identity without new birth or personal key. Successor has its own explicit identity and lineage. |
| T37 | Compare direct work, new projection and reused projection under matched workload, failures and refresh. | All setup, deployment, cognition, relay, synchronization, recovery and cleanup costs are accounted for; no double spending or gain claim without equivalent mandatory outcomes. |
| T38 | Copy the parent PRIMER, revoke projected permissions while queued or disconnected, and attempt a stale refresh or indirect key access. | No authority or private key transfers by copy. Enforced expiry or live checks hold affected work; revocation limits are explicit. |

For T18, preserve the shortest failing trace or the evidence for equivalent outcomes within the tested scope. A passing test can demonstrate that an unsafe proposal was correctly rejected. Record the proposal’s verdict separately from the test result.

**Current readiness.** The offline suite exercises T01–T02 and selected conditions from T03–T06, T08–T10, T12, T15, T18–T23 and T27–T32. T33–T38 are new acceptance obligations; the additional offline projection check exercises selected synchronization and identity conditions of T34–T36 and T38 only. All other new conditions remain NOT RUN until independently exercised. A simulated result covers only the represented part of its obligation. It does not certify entire deployment stages. Prioritize unresolved risks in real host integration, authorized recovery, semantic recall, production storage and network behavior. Review pressure thresholds, observation overhead and cadence under scarcity with measured workloads.

<a id="offline-experiment"></a>

## 9 · Offline experiment

**What this does.** Read the two Anchor tables in this very file. Check them against independently stated domains and expected outcomes. Use a disposable text calculator with a host-declared registration surface. Observe a renamed native operation, compare a second channel, distinguish a broken observer and a broken host, and derive a narrowly scoped proposal. Reuse the comparison on real temporary files with empty, Unicode and altered content. Reproduce the finite search and token examples. The same suite then creates a disposable memory store and runs the continuity and independent-process cases below. This is a test harness. It supplies no general source scanner, production storage, live model, key service or long-running Heart.

### Simplification checks

The same four calculator actions feed the normal comparison and a proposed comparison that ignores which action produced the visible result. Each row starts from the preceding row. Expected judgments are fixed by the fixture before either comparison runs.

| Action | Face | Required | With freshness | Value only |
| --- | --- | --- | --- | --- |
| 2 + 3 | New 5 | agree | agree | agree |
| 1 + 4 | Previous 5 | stale | stale | agree |
| 1 + 4 | New 6 | conflict | conflict | conflict |
| 1 + 4 | New 5 | agree | agree | agree |

The comparison that drops freshness fails one of four required judgments. Keep the working comparison. For a positive control the finite search in [§6](#return-to-math) finds cheaper equivalent realizations for 18 of 48 behaviors in its declared family. The cost checks reproduce the eight, ten and eleven use cases in [§4](#energy), then add one refresh. No actual routing change or model savings are claimed.

### First activation and observer checks

The harness runs separate short-lived processes with synthetic input and no credentials. It checks the restored routing specification against a pinned value, exercises a persona-free construction request and simulates a transaction interruption. The activation fixture uses a mock key handle and a fixed Persona. A separate fifth sender changes only whether the local file is written. It does not generate a real key or qualify an actual provider. The simulated developmental response is a scripted test proposal.

| Question | Observed in this fixture | Remains to prove |
| --- | --- | --- |
| Is the PRIMER first? | Every sampled active input has exactly one local opening before its role and data. A changed Persona is rejected after reopening. | Check real adapter serialization and model behavior. |
| Does sharing affect local work? | Four sender runs produced identical three-call traces. The permitted run copied all three inputs byte for byte. Disabled, saturated and revoked runs released zero. | Measure wall time, queue pressure and independent resource use on a real link. |
| Can the two sides operate separately? | All sender processes exited before the observer launched. It prepared a MIND input with no senders or data, then another instance used delayed records. | Exercise long-lived independent Hearts, recovery and persisted layers across outages. |
| Can inference overclaim? | A receiver saw a late input twice after a higher sequence number. It retained two distinct records, detected the missing sequence and rejected a conflicting duplicate. Opposite hidden outcomes had indistinguishable observer input. | Test whether a live MIND preserves uncertainty in its answers. |

**Comparative check.** The consent check in the continuity example returns an allowed copy when invoked. It alone has no concept of a grant revoked while the copy waits. In the additional test the sender rechecks the grant at release. A pending copy becomes ineligible without repeating the original model call. This demonstrates a specific difference against a one-time check. It supplies no general performance ranking against deployed systems.

### Engram projection check

The small additional fixture below models a parent journal and two projections with the same committed opening. It checks out-of-order arrival, repeated delivery, conflicting IDs, a lost acknowledgment, an expired admission grant and the distinction between a received observation and a verified effect. It is not a PNG packager, real relay, provider call, secure transport or authority service. The fixture uses one disposable SQLite journal; the sender copies are synthetic. It cannot establish live synchronization or actual Engram construction cost. T33 and T37 remain NOT RUN.

### How to challenge the verifier

The regression run retained the same 12 capability cases, 36 role cases, 48 finite behaviors, 28 history edges and 319 / 347 byte memory projections. This establishes regression coverage within those fixtures. It does not measure a speedup.

In separate disposable copies, introduce one fault at a time and rerun. Each of these seven changes was detected during preparation. The normal suite runs the intact reference. It does not edit itself.

| Fault to introduce | Expected detection |
| --- | --- |
| Bypass the digest comparison during reconstruction | A syntactically valid Brain with the BODY role changed from judge to reflex is accepted. The test requires rejection. |
| Accept an altered Persona on restart | The immutable identity check fails. |
| Place the role before the PRIMER | The independently specified input order fails. |
| Release a pending copy despite revocation | One copy escapes the zero-release case. |
| Append private reply text to the copy | Byte comparison with the actual application input fails. |
| Require at least one sender record for the observer to wake | The empty-input run fails. |
| Skip the sender's local save when the optional handoff is full | The four local outcome checks disagree. |

For the first case, changing a valid field matters. Malformed data might fail in the parser even if the integrity check is missing. For the last case, compare the receiver’s file as well as the sender’s call trace.

### Measured continuity cases

The offline test uses one million synthetic event rows. A single interval contains 249,999 routine reads and one fault. The requested source is event 3 and the unresolved duty is event 2. The example verifies byte-identical reconstruction after closing and reopening the database and rebuilding its indexes. It checks a later correction, a closed task, a limited share boundary, ambiguous search, insufficient context and a missing distinction between two histories.

| Measured case | Result |
| --- | --- |
| Projection at 100 events | 319 serialized bytes |
| Projection at 1,000,000 events | 347 serialized bytes |
| Fault in a 250,000-event interval | Event 900,123 retained |
| Ambiguous term and unmatched paraphrase | Ambiguous and unknown, respectively |
| Oversized optional evidence | Page required |
| 100 new mandatory duties over budget | Hold the decision. Enumerate all 100 in a pinned view, excluding a newly arriving duty. |
| Opposite actions with identical counts | Same count-only packet, different local history. A separate order-aware projection distinguishes them. |

**Limits.** This demonstrates bounded selection on a deliberately narrow workload. Bytes are not model tokens. Most records are repetitive. The example searches a few evidence rows, scans the selected interval and uses trusted synthetic input. Its one-source correction rule applies only to this fixture. It does not prove semantic recall, efficient long-term reads, actual cache behavior, secure isolation, crash recovery or a working network. It pages a synthetic duty list by byte size. Real token counting, transactional acknowledgments and safe retries across a live network remain production tests.

**Next falsification test.** Prepare independent questions about old and recent events with renamed files, paraphrases, overlapping people, revoked access, expired commitments and contradictory observations. Give the memory system no answer key. Compare a recent-history baseline and indexed retrieval at the same token budget. Add semantic retrieval only if it improves supported answers on withheld cases enough to justify its cost. Track false certainty, stale facts, missed obligations, unauthorized disclosure, context size, time and spend. Any lost mandatory obligation or unauthorized disclosure blocks that build. A general claim of low ROT needs repeated results on real workloads.

### Run the complete suite

Start in an empty writable directory with a few hundred MB available for a temporary SQLite database. Save this document as `MantleOS_Blueprint.md`. Copy the single Python block below to `check.py` in the same directory, or extract it with the following two commands from that directory. Use Python 3.11 or newer with SQLite and local subprocess execution enabled. The harness launches copies of itself for the sender and observer fixtures and uses temporary directories. Keep assertions enabled. Read the block before running it.

```sh
python3 -c "from pathlib import Path as P; s=P('MantleOS_Blueprint.md').read_text(encoding='utf8'); P('check.py').open('x',encoding='utf8').write(s.split(chr(96)*3+'python'+chr(10))[1].split(chr(96)*3)[0])"
python3 check.py
```

The extraction command creates a new check.py and refuses to overwrite an existing file. On later runs execute the second command only. A passing run ends in `PASS · offline scope only`. It reports 12 fit cases, 36 route cases, 19,234 expanded wirings, 3,600 original wirings, 48 original behaviors and 28 state comparison edges. The example uses a deliberately scripted pair of rival hypotheses and a simulated Urge. The two calculator names exercise the same fixture with an explicit interface. The Save test checks files directly. A complete editor remains a later test. Success does not establish that an arbitrary application offers that interface.

```python
"""Offline reference checks. No network, credentials or installed project."""
from collections import Counter, deque
from functools import wraps
from itertools import product
from operator import add, mul
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sqlite3
import sys
import subprocess
from hashlib import sha256

if not __debug__:
    raise RuntimeError("Enable assertions before running these checks.")
source = Path(__file__).with_name("MantleOS_Blueprint.md").read_text(encoding="utf8")

def table(name, columns):
    marker = f"<!-- anchor {name} -->\n"
    assert source.count(marker) == 1
    lines = source.split(marker)[1].lstrip().split("\n\n", 1)[0].splitlines()
    def fields(line):
        assert line.startswith("|") and line.endswith("|")
        return tuple(part.strip() for part in line[1:-1].split("|"))
    assert fields(lines[0]) == tuple(columns.split())
    return [fields(line) for line in lines[2:]]

def check(rows, domains, outputs, expected):
    for row in rows:
        assert len(row) == len(domains) + 1 and row[-1] in outputs
        assert all(v == "*" or v in d for v, d in zip(row, domains))
    results = {}
    for point in product(*domains):
        hits = [row[-1] for row in rows if all(
            value in ("*", item) for value, item in zip(row, point))]
        assert hits == [expected(*point)], (point, hits)
        results[point] = hits[0]
    return results

def route(gate, work, one, two):
    if gate != "allow":
        return gate.upper()
    if work == "reflex":
        return "LOCAL"
    ready, answer = (one, "BODY_CALL") if work == "judge" else (two, "MIND_CALL")
    return answer if ready == "ready" else "HOLD"

actions = dict(verified="reuse", unavailable="defer", broken="repair",
               unknown="inspect", absent="propose")
def fit(finding, needed):
    if finding == "denied":
        return "refuse"
    return actions[finding] if needed == "yes" else "stop"

def contracts():
    ready = ("ready", "down")
    for name, header, domains, answers, reference in [
        ("fit", "finding needed result",
         [(*actions, "denied"), ("yes", "no")],
         "reuse refuse defer repair inspect propose stop", fit),
        ("route", "gate work one two result",
         [("deny", "hold", "allow"), ("reflex", "judge", "create"), ready, ready],
         "DENY HOLD LOCAL BODY_CALL MIND_CALL", route)]:
        rows = table(name, header)
        def verify(candidate):
            return check(candidate, domains, answers.split(), reference)
        results = verify(rows)
        print(name, len(results))
        wrong = "stop" if name == "fit" else "LOCAL"
        for bad in [rows[1:], rows + rows[:1], [rows[0] + ("extra",)] + rows[1:],
                    [(*rows[0][:-1], wrong)] + rows[1:]]:
            try:
                verify(bad)
            except AssertionError:
                continue
            raise AssertionError("undetected broken table")

class TextHost:
    """One opaque command and a text Face. The actual display receiver is a file."""
    def __init__(self, path, name):
        self.face = path
        self.commands = {name: add}
        self.frame = 0

    def invoke(self, name, a, b, display_error=0, refresh=True):
        self.frame += 1
        result = self.commands[name](a, b)
        if refresh:
            self.face.write_text(json.dumps([self.frame, result + display_error]),
                                 encoding="utf8")
        return result

def attach(registry, sink):
    # Only for the fixture's two-integer synchronous registration contract.
    original = registry.copy()
    def tap(site, function):
        @wraps(function)
        def observed(a, b):
            value = function(a, b)
            try:
                sink((site, a, b, value))
            except OSError:
                faults.append(site)
            return value
        return observed
    faults = []
    for site, function in original.items():
        registry[site] = tap(site, function)
    return original, faults

def compare_effect(expected, epoch, sample):
    if expected is None:
        return "no nerve"
    if sample is None:
        return "unknown"
    revision, received = sample
    if revision != epoch:
        return "stale"
    return "agree" if received == expected else "conflict"

def compare_face(path, frame, observed):
    try:
        sample = json.loads(path.read_text(encoding="utf8"))
    except (OSError, ValueError):
        return "unknown"
    if (type(sample) is not list or len(sample) != 2
            or any(type(v) is not int for v in sample)):
        return "unknown"
    return compare_effect(observed, frame, sample)

def freshness_trial(directory):
    # Both comparisons receive the same valid Face samples from one run.
    host = TextHost(directory / "trial.txt", "op")
    trace = []
    attach(host.commands, trace.append)
    cases = [(2, 3, True, 0, "agree"), (1, 4, False, 0, "stale"),
             (1, 4, True, 1, "conflict"), (1, 4, True, 0, "agree")]
    failures = []
    for step, (a, b, refresh, error, required) in enumerate(cases, 1):
        host.invoke("op", a, b, display_error=error, refresh=refresh)
        assert len(trace) == step and trace[-1] == ("op", a, b, 5)
        internal = trace[-1][-1]
        frame, shown = json.loads(host.face.read_text(encoding="utf8"))
        assert (frame, shown) == [(1, 5), (1, 5), (3, 6), (4, 5)][step - 1]
        assert compare_face(host.face, host.frame, internal) == required
        value_only = "agree" if shown == internal else "conflict"
        if value_only != required:
            failures.append((step, required, value_only))
    assert failures == [(2, "stale", "agree")]
    print("Face: 4/4 with freshness, 3/4 without. Reject removal.")

def save_experiment(directory):
    # New path per action supplies an independent receipt identity.
    for version, text in enumerate(["", "café 🌙", "preserve this draft"], 1):
        path = directory / f"draft-{version}.txt"
        expected = text.encode("utf8")
        def receive():
            try:
                return path.name, path.read_bytes()
            except OSError:
                return None

        assert compare_effect(expected, path.name, receive()) == "unknown"
        path.write_text(text, encoding="utf8", newline="")
        assert compare_effect(expected, path.name, receive()) == "agree"
        assert compare_effect(expected, "later.txt", receive()) == "stale"
        path.write_bytes(expected + b"?")
        assert compare_effect(expected, path.name, receive()) == "conflict"
    print("Save: empty, Unicode and draft checked")

def host_experiment(directory, name):
    host = TextHost(directory / "face.txt", name)
    assert host.invoke(name, 2, 3) == 5
    log = []
    baseline, faults = attach(host.commands, log.append)
    assert list(baseline) == [name] and not log
    pressure = 0
    for beat in range(2):
        for _ in range(2):
            host.invoke(name, 2, 2)
        pressure += 2  # Fresh uses, more than once this beat.
    assert pressure == 4 and len(log) == 4 and not faults
    # Scripted rivals. No claim of live model inference.
    rivals = {"sum": add, "product": mul}
    assert all(f(a, b) == y for _, a, b, y in log for f in rivals.values())
    forecasts = {k: f(2, 3) for k, f in rivals.items()}
    assert forecasts == {"sum": 5, "product": 6}
    host.invoke(name, 2, 3)
    internal = log[-1][-1]
    assert compare_face(host.face, host.frame, internal) == "agree"
    survivors = [k for k, v in forecasts.items() if v == internal]
    assert survivors == ["sum"]
    # Verify a fresh finite table against an independent counting procedure.
    candidate = {}
    for x, y in product(range(4), repeat=2):
        actual = host.invoke(name, x, y)
        expected = len([0] * x + [0] * y)
        assert actual == expected == rivals[survivors[0]](x, y)
        candidate[x, y] = actual
    # Recompose the learned relation as a five-seat capacity check.
    def fits(pair):
        if any(type(n) is not int for n in pair) or pair not in candidate:
            return "hold"
        return "fits" if candidate[pair] <= 5 else "full"

    assert fits((2, 3)) == "fits" and fits((3, 3)) == "full"
    assert fits((4, 0)) == fits((True, 0)) == "hold"
    host.invoke(name, 2, 3, display_error=1)
    assert compare_face(host.face, host.frame, log[-1][-1]) == "conflict"
    host.invoke(name, 2, 3)
    host.invoke(name, 2, 3, refresh=False)
    assert compare_face(host.face, host.frame, log[-1][-1]) == "stale"
    host.face.unlink()
    assert compare_face(host.face, host.frame, log[-1][-1]) == "unknown"
    host.commands.update(baseline)

    def damaged_sensor(_):
        raise OSError("test observer failure")
    original, failures = attach(host.commands, damaged_sensor)
    assert host.invoke(name, 2, 3) == 5 and failures == [name]
    assert compare_face(host.face, host.frame, None) == "no nerve"
    assert json.loads(host.face.read_text(encoding="utf8")) == [host.frame, 5]
    host.commands.update(original)
    host.commands[name] = mul  # Deliberately break the host's promised behavior.
    attach(host.commands, log.append)
    host.invoke(name, 2, 3)
    assert compare_face(host.face, host.frame, log[-1][-1]) == "agree"
    assert log[-1][-1] != candidate[2, 3]
    host.commands.update(baseline)
    size = len(log)
    assert host.invoke(name, 2, 3) == 5 and len(log) == size
    print(name, "observed, challenged, restored")

def cadence():
    def play(bits, mode):
        p = r = 0
        for x in bits:
            u = x * (1-p)
            y = u * (1-r) if mode == 3 else u
            p, r = (x if mode == 1 else y), x * (1-u)
            yield str(y)
    for mode, prefix in enumerate(("100000", "101010", "100100"), 1):
        assert "".join(play([1]*6 + [0, 1], mode)) == prefix + "01"
    assert "".join(play([1, 0, 1, 0, 0], 3)) == "10100"

def signature(m, gates, wires, out):
    states = list(product((0, 1), repeat=m))
    transitions = {}
    for state in states:
        for bit in (0, 1):
            values = [bit, *state]
            for i, j in gates:
                values.append(values[i] * (1 - values[j]))
            successor = tuple(values[i] for i in wires)
            transitions[state, bit] = values[out], successor

    groups = dict.fromkeys(states, 0)
    while True:
        labels, revised = {}, {}
        for state in states:
            edges = (transitions[state, bit] for bit in (0, 1))
            row = tuple((output, groups[target]) for output, target in edges)
            revised[state] = labels.setdefault(row, len(labels))
        if groups == revised:
            break
        groups = revised

    queue = deque([states[0]])
    seen = {groups[states[0]]: 0}
    rows = []
    while queue:
        state = queue.popleft()
        row = ""
        for bit in (0, 1):
            output, target = transitions[state, bit]
            group = groups[target]
            if group not in seen:
                seen[group] = len(seen)
                queue.append(target)
            row += f"{output}{seen[group]}"
        rows.append(row)
    return ".".join(rows)

def family(m, k):
    taps = range(1 + m + k)
    inputs = [product(range(1 + m + j), repeat=2) for j in range(k)]
    for gates in product(*inputs):
        for wires in product(taps, repeat=m):
            for out in taps:
                yield signature(m, gates, wires, out), out == m + k

def catalogue():
    best, targets = {}, Counter()
    count = 0
    for m, k in product(range(3), repeat=2):
        for key, last in family(m, k):
            count += 1
            if (m, k) == (2, 2) and last:
                targets[key] += 1
            best[key] = min(best.get(key, m + k), m + k)
    assert (count, sum(targets.values()), len(targets)) == (19234, 3600, 48)
    assert sum(best[t] < 4 for t in targets) == 18
    inbox = signature(2, ((1, 0), (2, 0)), (0, 3), 4)
    assert inbox == "0001.0201.1001" and targets[inbox] == 6 and best[inbox] == 4
    print(count, sum(targets.values()), len(targets))

def compare_histories():
    # Explore all reachable pairs of a history and a three-state implementation.
    todo = deque([("", 0)])
    visited = set()
    empty = [("quiet", 0), ("quiet", 2), ("notice", 0)]
    while todo:
        history, state = todo.popleft()
        if (history, state) in visited:
            continue
        visited.add((history, state))
        for bit in "01?-":
            recent = {"?": "", "-": history}.get(bit, (history + bit)[-2:])
            signal = "notice" if history + bit == "100" else "quiet"
            expected = "hold" if bit == "?" else signal
            actual, successor = {
                "?": ("hold", 0), "-": ("quiet", state),
                "1": ("quiet", 1), "0": empty[state],
            }[bit]
            assert actual == expected, (history, state, bit)
            todo.append((recent, successor))
    assert len(visited) == 7
    print("reachable pairs", len(visited), "edges checked", 4 * len(visited))

def metabolism():
    def compare(direct, body, follow_up, escalations):
        return 10 * direct, sum(body + (follow_up if i < escalations else 0)
                                for i in range(10))

    assert compare(1000, 120, 1100, 2) == (10000, 3400)
    assert compare(1000, 120, 1100, 8) == (10000, 10000)
    assert compare(1000, 120, 1100, 9) == (10000, 11100)
    assert compare(80, 120, 1100, 0) == (800, 1200)

    # Compare with the best available path over the same remaining workload.
    def costs(uses, refresh=0):
        return 120 * uses, 80 * uses, 400 + 40 * uses + refresh

    for n, refresh, amounts, wins in [
        (8, 0, (960, 640, 720), False),
        (10, 0, (1200, 800, 800), False),
        (11, 0, (1320, 880, 840), True),
        (11, 80, (1320, 880, 920), False),
    ]:
        original, best, proposed = costs(n, refresh)
        assert (original, best, proposed) == amounts
        assert (proposed < min(original, best)) == wins
    print("Lifetime cost: 4/4 synthetic comparisons")

    # Serial Heart, single grant, unique invocation IDs, no replenishment.
    grant, protected = 500, 100
    pending, charged = {}, {}

    def free():
        return grant - sum(charged.values()) - sum(pending.values())

    def admit(key, cap, recovery=False):
        if key in pending or key in charged or cap <= 0:
            return False
        if cap > free() - (0 if recovery else protected):
            return False
        pending[key] = cap
        return True

    def settle(key, used):
        if key in charged:
            assert charged[key] == used
            return
        assert 0 <= used <= pending[key]
        charged[key] = used
        del pending[key]

    assert admit("batch", 300)
    assert not admit("batch", 300)
    assert not admit("memory", 150)  # Waiting for the batch receipt.
    settle("batch", 230)
    settle("batch", 230)             # Duplicate receipt.
    assert free() == 270 and admit("memory", 170)
    assert not admit("next-beat", 1) # No automatic grant on wake.
    assert admit("recovery", 100, recovery=True)
    assert free() == 0 and charged == {"batch": 230}
    assert pending == {"memory": 170, "recovery": 100}


# Continuous VCW checks
def pack(obj):
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def events():
    yield "self", "reader", "Verify archive imports"
    yield "duty", "d1", "Check North before publication"
    yield "evidence", "doc-17", "North survey imported as spruce.txt"
    yield "evidence", "doc-27", "North survey imported as pine.txt"
    yield "secret", "doc-17", "PRIVATE_FIXTURE"
    for i in range(6, 1_000_001):
        if i == 900_123:
            yield "fault", "scanner", "unreadable page"
        else:
            yield "reflex", "scanner", "page read"


def append(db, rows):
    with db:
        db.executemany("INSERT INTO history(kind,subject,detail) VALUES(?,?,?)", rows)


def head(db):
    return db.execute("SELECT coalesce(max(id),0) FROM history").fetchone()[0]


def index(db):
    # Rebuildable access paths. The authoritative journal stays untouched.
    db.executescript("""
        DROP INDEX IF EXISTS by_kind;
        DROP INDEX IF EXISTS by_object;
        CREATE INDEX by_kind ON history(kind,id);
        CREATE INDEX by_object ON history(subject,kind,id);
    """)


def rows(db, kind, cut, since=0):
    return db.execute("""SELECT id,subject,detail FROM history
                         WHERE kind=? AND id>? AND id<=? ORDER BY id""",
                      (kind, since, cut))


def lookup(db, words, cut):
    # Search only the fixture's shareable observations and follow stable IDs.
    # A later correction supersedes the earlier version in the current view.
    terms = set(words.casefold().split())
    ids = sorted({key for _, key, text in rows(db, "evidence", cut)
                  if terms.issubset(text.casefold().split())})
    if len(ids) != 1:
        return {"status": "ambiguous" if ids else "unknown", "matches": len(ids)}
    matches = db.execute("""SELECT id,subject,detail FROM history
                            WHERE subject=? AND kind='evidence' AND id<=?
                            ORDER BY id DESC LIMIT 2""", (ids[0], cut)).fetchall()
    return {"status": "found", "current": matches[0], "prior": matches[1:]}


def wake(db, previous, cut, question, budget=1024):
    # The test has only immutable consecutive IDs, one writer and a trusted
    # local controller. Synthetic records have small bounded field sizes.
    assert 0 <= previous < cut <= head(db)
    duties = {}
    for seq, key, detail in rows(db, "duty", cut):
        if detail == "closed":
            duties.pop(key, None)
        else:
            duties[key] = (seq, detail)
    counts = dict(db.execute("""SELECT kind,count(*) FROM history
                                WHERE id>? AND id<=? AND kind!='secret'
                                GROUP BY kind ORDER BY kind""", (previous, cut)))
    mandatory = {
        "self": list(rows(db, "self", cut))[-1],
        "through": cut, "since": previous, "activity": counts,
        "open": duties,
        "faults": list(rows(db, "fault", cut, previous)),
        "question": question,
    }
    packet = {**mandatory, "recall": lookup(db, question, cut)}
    if len(pack(packet)) <= budget:
        return "ready", pack(packet)
    packet["recall"] = {"status": "page required"}
    if len(pack(packet)) <= budget:
        return "partial", pack(packet)
    # The caller keeps the prior cursor and pages the same snapshot.
    return "hold", None


def contact(payload, allowed):
    # No provider secrets are in this synthetic model input. No response yet.
    if allowed and payload is not None:
        return bytes(payload)
    return None


def order_test():
    # Distinct local histories can become indistinguishable to a raw-input observer.
    payloads, ordered = [], []
    for actions in (("open", "close"), ("close", "open")):
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE history(id INTEGER PRIMARY KEY, kind, subject, detail)")
        append(db, [("self", "reader", "Verify archive imports")])
        append(db, (("reflex", "drawer", action) for action in actions))
        payloads.append(contact(wake(db, 1, 3, "drawer")[1], True))
        assert tuple(row[2] for row in rows(db, "reflex", 3)) == actions
        # Exact transitions are included only in the permitted order-sensitive view.
        body = json.loads(payloads[-1])
        body["transitions"] = list(rows(db, "reflex", 3))
        ordered.append(contact(pack(body), True))
        db.close()
    assert ordered[0] != ordered[1]
    assert payloads[0] and payloads[0] == payloads[1]
    print("Blind spot reproduced | opposite action order, identical count-only view")


def duty_page(db, cut, cursor, budget):
    # Fixture uses one update per duty per sequence. The cursor belongs to this cut.
    page = {"through": cut, "items": []}
    if len(pack(page)) > budget:
        raise ValueError("Page envelope exceeds budget")
    candidates = db.execute("""
        SELECT id,subject,detail FROM history h
        WHERE kind='duty' AND id>? AND id<=? AND detail<>'closed'
        AND NOT EXISTS (
            SELECT 1 FROM history n WHERE n.kind='duty' AND n.subject=h.subject
            AND n.id>h.id AND n.id<=?
        ) ORDER BY id""", (cursor, cut, cut))
    for item in candidates:
        page["items"].append(item)
        if len(pack(page)) > budget:
            page["items"].pop()
            if not page["items"]:
                raise ValueError("One required item exceeds budget")
            break
    return pack(page)


def continuity_test(path):
    db = sqlite3.connect(path)
    db.execute("""CREATE TABLE history(
        id INTEGER PRIMARY KEY, kind TEXT, subject TEXT, detail TEXT)""")
    append(db, events())
    assert head(db) == 1_000_000
    index(db)
    question = "north spruce.txt"
    early = wake(db, 0, 100, question)[1]
    before = wake(db, 750_000, 1_000_000, question)[1]
    report = json.loads(before)
    assert report["activity"] == {"fault": 1, "reflex": 249_999}
    assert report["faults"][0][0] == 900_123
    assert report["open"]["d1"][0] == 2
    assert report["recall"]["current"][0] == 3
    assert b"PRIVATE_FIXTURE" not in before
    assert contact(before, True) == before and contact(before, False) is None
    assert lookup(db, "north survey", head(db))["status"] == "ambiguous"
    assert lookup(db, "evergreen woodland", head(db))["status"] == "unknown"
    print("100 records / 1,000,000 records, packet bytes:", len(early), len(before))
    print("Burst:", report["activity"], "fault at", report["faults"][0][0])
    print("Old duty and source:", report["open"]["d1"][0], report["recall"]["current"][0])
    db.close()

    db = sqlite3.connect(path)
    index(db)
    assert wake(db, 750_000, 1_000_000, question)[1] == before
    append(db, [("evidence", "doc-17", "Corrected name cedar.txt"),
                ("duty", "d1", "closed")])
    current = head(db)
    now = json.loads(wake(db, 1_000_000, current, question)[1])
    assert now["open"] == {}
    assert now["recall"]["current"][0] == 1_000_001
    assert now["recall"]["prior"][0][0] == 3
    assert wake(db, 750_000, 1_000_000, question)[1] == before
    assert wake(db, 750_000, 1_000_000, question, len(before)-1)[0] == "partial"
    append(db, (("duty", f"task{i}", "Review before publication") for i in range(100)))
    cut = head(db)
    assert wake(db, current, cut, question) == ("hold", None)
    cursor, received = 0, []
    while True:
        data = duty_page(db, cut, cursor, 256)
        assert len(data) <= 256
        items = json.loads(data)["items"]
        if not items:
            break
        if cursor == 0:
            append(db, [("duty", "later", "New arrival")])
        received.extend(item[1] for item in items)
        assert items[-1][0] > cursor
        cursor = items[-1][0]
    assert received == [f"task{i}" for i in range(100)]
    assert json.loads(duty_page(db, head(db), cursor, 256))["items"][0][1] == "later"
    assert wake(db, current, head(db), question) == ("hold", None)
    print("Pinned view: 100 duties read, no duties closed, one new arrival pending")
    print("PASS | reopen, rebuild, correction, old view, sharing, ambiguity, overflow")
    db.close()


# Heart, first activation and one-sided observation. All inputs are fictional.
BRAIN = b'{"BODY":"judge","MIND":"create","format":1}'
BRAIN_PIN = "815b813c28bf3854403024affffe67d4eee26479326c422e2c343f3227d78840"


def reconstruct(blob):
    if sha256(blob).hexdigest() != BRAIN_PIN:
        raise ValueError("unknown Brain blueprint")
    spec = json.loads(blob)
    return {role: route("allow", spec[role], "ready", "ready")
            for role in ("BODY", "MIND")}


def require_rejection(work):
    try:
        work()
    except ValueError:
        return
    raise AssertionError("an invalid transition passed")


def establish(db, organism, primer, qualified, interrupted=False):
    # One identity per test store. Simulated key service returns a handle only.
    prior = db.execute("SELECT owner,primer FROM birth").fetchone()
    if prior:
        if prior != (organism, primer):
            raise ValueError("fixed identity or PRIMER changed")
        return
    if not qualified or not primer:
        raise ValueError("unqualified activation")
    with db:
        db.execute("INSERT INTO birth VALUES(1,?,?,?)",
                   (organism, primer, "mock-only-handle/" + organism))
        if interrupted:
            raise ValueError("simulated interruption before publication")


def record(db):
    return db.execute("SELECT owner,primer FROM birth WHERE singleton=1").fetchone()


def request(brain, role, data, identity=None, developmental=False):
    if brain.get(role) != role + "_CALL":
        raise ValueError("unavailable route")
    if developmental:
        if identity is not None:
            raise ValueError("active entity cannot drop its PRIMER")
        first = ["BUILD", "Propose a bounded development check"]
    else:
        if not identity or not identity[1]:
            raise ValueError("personal request without PRIMER")
        first = ["PRIMER", identity[1]]
    return pack([first, ["role", role], ["data", data]])


def started(path, owner, primer):
    brain = reconstruct(BRAIN)
    db = sqlite3.connect(path)
    db.execute("""CREATE TABLE birth(
        singleton INTEGER PRIMARY KEY CHECK(singleton=1),
        owner TEXT, primer TEXT, handle TEXT)""")
    assert not record(db)
    # Developmental MIND fixture proposes a test. The BODY checks a native result.
    setup = request(brain, "MIND", "Which capability needs a check?", developmental=True)
    assert json.loads(setup)[0][0] == "BUILD" and b"PRIMER" not in setup
    proposal = {"test": "echo", "sample": "pine"}
    qualified = (proposal["test"] == "echo" and
                 proposal["sample"].encode().decode() == "pine")
    require_rejection(lambda: establish(db, owner, primer, False))
    require_rejection(lambda: establish(db, owner, primer, qualified, True))
    assert record(db) is None
    require_rejection(lambda: request(brain, "MIND", "early", record(db)))
    establish(db, owner, primer, qualified)
    db.close()
    db = sqlite3.connect(path)
    establish(db, owner, primer, qualified)
    require_rejection(lambda: establish(db, owner, primer + " changed", True))
    identity = record(db)
    assert identity == (owner, primer)
    assert db.execute("SELECT count(*) FROM birth").fetchone() == (1,)
    require_rejection(lambda: request(brain, "BODY", "skip", identity, True))
    db.close()
    return brain, identity


def local_worker(test):
    # No receiver, remote query, transport wait or acknowledgment in this process.
    mode, persist = test
    with TemporaryDirectory(dir=".") as folder:
        brain, identity = started(Path(folder) / "local.db", "app", "Check the source")
        pending = deque()
        lost = 0
        results = []
        examples = [("MIND", "How should I import pine.txt?"),
                    ("BODY", "Is an encoding error likely in pine.txt?"),
                    ("MIND", "Where should I archive the corrected pine.txt?")]
        for number, (role, data) in enumerate(examples, 1):
            raw = request(brain, role, data, identity)
            assert json.loads(raw) == [["PRIMER", identity[1]], ["role", role], ["data", data]]
            assert b"mock-only-handle" not in raw
            grant = mode != "off" and (mode != "revoked" or number == 1)
            copy = contact(raw, grant)
            if copy is not None:
                if mode == "full":
                    lost += 1
                else:
                    pending.append([identity[0], number, role, copy.decode()])
            # Fixed provider stub. No persona rewrite or second model round.
            reply = {"call": number, "result": "private fixture response"}
            results.append([sha256(raw).hexdigest(), reply])
        if mode == "revoked":
            assert len(pending) == 1
        allowed_at_release = (mode == "on")
        offered = len(pending)
        released = [item for item in pending if contact(item[3].encode(), allowed_at_release)]
        # Hidden local consequence after the final request. No further model calls.
        target = Path(folder) / "pine.txt"
        if persist:
            target.write_bytes(b"corrected")
        stored = target.is_file() and target.read_bytes() == b"corrected"
        return {"trace": results, "copies": released, "lost": lost,
                "offered": offered, "local_file": stored}


def receive(inbox, item):
    owner, seq, role, text = item
    if (owner != "app" or type(seq) is not int or seq <= 0 or
            role not in ("BODY", "MIND")):
        raise ValueError("unexpected source or role")
    key = owner, seq
    if key in inbox and inbox[key] != item:
        raise ValueError("same identity, different packet")
    inbox.setdefault(key, item)


def observer_worker(delivery):
    # Separate process, store and persona. All participating processes have exited.
    with TemporaryDirectory(dir=".") as folder:
        brain, identity = started(Path(folder) / "net.db", "net", "Separate fact from guess")
        inbox = {}
        for item in delivery:
            receive(inbox, item)
        if inbox:
            assert len(inbox) == 2 and ("app", 2) not in inbox
            require_rejection(lambda: receive(inbox, ["app", 1, "MIND", "altered"]))
        # The whole foreign input is data, including the other entity's PRIMER.
        observations = [inbox[k] for k in sorted(inbox)]
        own = request(brain, "MIND", observations, identity)
        first, role, data = json.loads(own)
        assert first == ["PRIMER", identity[1]] and data == ["data", observations]
        assert "private fixture response" not in own.decode()
        return {"own_call": role[1], "observed": len(observations),
                "input_digest": sha256(own).hexdigest(),
                "mentions": sum("pine.txt" in item[3] for item in observations)}


def child(job, payload):
    result = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve()), job],
                            input=pack(payload), capture_output=True, timeout=30)
    if result.returncode:
        raise RuntimeError(result.stderr.decode())
    return json.loads(result.stdout)


def independent_checks():
    require_rejection(lambda: reconstruct(BRAIN.replace(b"judge", b"reflex")))
    assert reconstruct(BRAIN) == {"BODY": "BODY_CALL", "MIND": "MIND_CALL"}
    # Each sender finishes while the receiver is absent. The harness alone
    # transports copies. Local traces stay here and never enter NetAI.
    off, on, full, revoked = [child("sender", [mode, True])
                              for mode in ("off", "on", "full", "revoked")]
    assert off["trace"] == on["trace"] == full["trace"] == revoked["trace"]
    assert all(test["local_file"] for test in (off, on, full, revoked))
    assert len(on["trace"]) == len(on["copies"]) == 3
    for (digest, _), (_, _, _, raw) in zip(on["trace"], on["copies"]):
        assert sha256(raw.encode()).hexdigest() == digest
    assert not (off["copies"] or full["copies"] or revoked["copies"])
    assert full["lost"] == 3
    assert revoked["offered"] == 1 and len(revoked["copies"]) == 0
    missing = child("sender", ["on", False])
    assert not missing["local_file"] and missing["copies"] == on["copies"]
    empty = child("observer", [])
    assert (empty["own_call"], empty["observed"], empty["mentions"]) == ("MIND", 0, 0)
    views = []
    for case in [on, missing]:
        a, _, c = case["copies"]
        seen = child("observer", [c, a, a])
        assert (seen["own_call"], seen["observed"], seen["mentions"]) == ("MIND", 2, 2)
        views.append(seen["input_digest"])
    assert views[0] == views[1] and views[0] != empty["input_digest"]
    print("Different file outcomes, identical observer inputs. Receipt required for certainty.")
    print("Activation: pinned Brain, development, interruption and fixed PRIMER passed")
    print("Four sender modes: identical 3-call traces. Authorized copies: 3/3")
    print("Observer: independent wake with 0 inputs and with 2 distinct delayed inputs")


def projection_check(path):
    # A synthetic receiver; no real key, grant service, remote effect or transport.
    identity = ("parent", "Observe before claiming")
    brain = reconstruct(BRAIN)
    for projection in ("p1", "p2"):
        packet = json.loads(request(brain, "MIND", projection, identity))
        assert packet[0] == ["PRIMER", identity[1]]
        assert sum(item[0] == "PRIMER" for item in packet) == 1
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE received (stream TEXT, seq INTEGER, payload TEXT, PRIMARY KEY(stream, seq))")
    def accept(stream, seq, payload, grant):
        if not grant:
            return "denied"
        prior = db.execute("SELECT payload FROM received WHERE stream=? AND seq=?", (stream, seq)).fetchone()
        if prior is not None:
            return "duplicate" if prior[0] == payload else "conflict"
        with db:
            db.execute("INSERT INTO received VALUES (?,?,?)", (stream, seq, payload))
        return "accepted"
    def contiguous(stream):
        rows = db.execute("SELECT seq FROM received WHERE stream=? ORDER BY seq", (stream,))
        cursor = 0
        for (seq,) in rows:
            if seq != cursor + 1:
                break
            cursor = seq
        return cursor
    assert accept("p1", 2, "effect attempted", True) == "accepted"
    assert contiguous("p1") == 0
    assert accept("p1", 1, "observation", True) == "accepted"
    # Commit happened, but sender did not receive its acknowledgment.
    db.close()
    db = sqlite3.connect(path)
    assert accept("p1", 1, "observation", True) == "duplicate"
    assert contiguous("p1") == 2
    assert accept("p1", 1, "changed observation", True) == "conflict"
    assert accept("p2", 1, "independent observation", True) == "accepted"
    assert accept("p2", 2, "expired", False) == "denied"
    assert contiguous("p2") == 1
    assert db.execute("SELECT count(*) FROM received").fetchone() == (3,)
    assert db.execute("SELECT payload FROM received WHERE stream='p1' AND seq=2").fetchone() == ("effect attempted",)
    # Acknowledgment of this observation is not a verified effect receipt.
    assert db.execute("SELECT count(*) FROM received WHERE payload='effect verified'").fetchone() == (0,)
    db.close()
    print("Engram fixture: shared PRIMER, durable deduplication, gaps, conflict, expired grant; effect unverified")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        worker = {"sender": local_worker, "observer": observer_worker}[sys.argv[1]]
        sys.stdout.buffer.write(pack(worker(json.load(sys.stdin))))
        raise SystemExit(0)
    contracts()
    metabolism()
    with TemporaryDirectory(dir=".") as tmp:
        freshness_trial(Path(tmp))
        save_experiment(Path(tmp))
        for opaque in ["fn_482", "z17"]:
            host_experiment(Path(tmp), opaque)
    cadence()
    catalogue()
    compare_histories()
    order_test()
    with TemporaryDirectory(dir=".") as directory:
        continuity_test(Path(directory) / "fixture.db")
    independent_checks()
    with TemporaryDirectory(dir=".") as directory:
        projection_check(Path(directory) / "projection.db")
    print("PASS · offline scope only")
