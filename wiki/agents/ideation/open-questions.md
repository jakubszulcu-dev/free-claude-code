---
type: open-questions
agent: ideation
status: active
createdAt: 2026-12-15T10:46:08.516Z
updatedAt: 2026-12-15T10:46:08.516Z
tags: []
---

# Open Questions
- **Q:** What is the minimum safe way to select a repository remotely without allowing arbitrary filesystem traversal?
  - _Why:_ Repository selection is necessary for remote session control but expands the local attack surface.
  - _Logged:_ 2026-12-15T10:46:08.211Z

- **Q:** Which local actions may run unattended, which require per-action approval, and which must always be denied from Telegram?
  - _Why:_ The answer defines the safety boundary for remote code execution.
  - _Logged:_ 2026-12-15T10:46:08.211Z

- **Q:** How should the owner distinguish a new session from a continuation when a message arrives without an explicit command?
  - _Why:_ Ambiguous session targeting can send work into the wrong repository or context.
  - _Logged:_ 2026-12-15T10:46:08.211Z

- **Q:** What information is sufficient to approve a command remotely without leaking secrets or overwhelming a phone-sized message?
  - _Why:_ Approvals must be informed, compact, and safe for Telegram delivery.
  - _Logged:_ 2026-12-15T10:46:08.211Z

- **Q:** What should happen to an in-flight turn when Telegram delivery fails after local work has already started?
  - _Why:_ Local mutation and remote delivery can fail independently and need a recoverable state model.
  - _Logged:_ 2026-12-15T10:46:08.211Z

- **Q:** Which recovery actions may the bot perform itself, and which should remain instructions for the owner at the machine?
  - _Why:_ Self-healing can improve availability but may also broaden remote control too far.
  - _Logged:_ 2026-12-15T10:46:08.211Z

- **Q:** How long should session history and operational audit events be retained locally?
  - _Why:_ Retention affects debugging, privacy, and disk growth for an owner-operated tool.
  - _Logged:_ 2026-12-15T10:46:08.211Z

