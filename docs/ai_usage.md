# AI Assistance Disclosure — TimePilot AI

**Course:** AI Agents  
**Project:** TimePilot AI – Adaptive Weekly Rescheduling Agent  
**Team:** Heba Azaiza and Sirin Suleiman  
**Milestones:** 1 and 2  
**Period:** November–December 2026

### Development Assistance — ChatGPT (OpenAI)

ChatGPT was used as a development and learning assistant throughout Milestones 1 and 2. Assistance included interpreting assignment requirements, explaining concepts, planning implementation, reviewing and debugging code, developing tests, analyzing execution results, and preparing documentation.

Representative prompts, incorporated work, corrections, verification activities, and limitations are documented in Parts A and B of this appendix. The exact ChatGPT model version was not consistently recorded and is therefore not claimed.

### Secondary Review — Claude (Anthropic)

Claude was used as a secondary AI assistant to review the Milestone 2 implementation and documentation against the assignment requirements. Its feedback highlighted areas requiring clarification or improvement, including model-assisted routing, execution-trace organization, and documentation consistency.

Suggestions were evaluated before incorporation, and resulting changes were checked through project execution and automated testing. Claude's review was not treated as independent proof of correctness.

### Runtime Model — Gemini (Google)

Gemini was integrated as an optional runtime model within the LangGraph `model_decision` node, rather than used as a separate coding assistant. One successful live availability-check scenario was observed in Google Colab. The default workflow and the 78 automated tests use deterministic mock routing.

This single demonstration does not establish comprehensive live-model reliability or coverage of all scheduling and approval scenarios.

### Responsibility and Verification

AI-generated suggestions were not assumed to be correct. The project team remains responsible for the submitted code, documentation, and test evidence.

The documented results reflect observed executions, including automated tests, generated traces, and the separately verified Gemini demonstration. Limitations and unfinished evaluation work are explicitly disclosed.
