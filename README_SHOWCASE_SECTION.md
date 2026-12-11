<!-- ===== Paste this block at the TOP of README.md, above "SMART-WATER LOOP – simulation code" ===== -->

# SMART-WATER LOOP 💧 SEMIEXPO Vietnam 2026 · TECH Zoomers Challenge

<p align="center">
  <img src="showcase/photos/final_pitch_hall.jpg" width="80%" alt="Final pitch at SEMIEXPO Vietnam 2026">
</p>

<p align="center">
  <b>🏆 Finalist, Third Prize</b>: selected from the semi-final as <b>one of the top 4 of 17 teams from 11 universities</b>, then pitched the final on stage during the SEMIEXPO Vietnam 2026 exhibition (Dec 3–4, 2026, Ho Chi Minh City), representing <b>Ho Chi Minh City University of Technology (HCMUT)</b>.
</p>

<p align="center">
  <a href="https://raw.githack.com/carillontom/smart-water-loop/main/live-rinse-twin.html"><b>▶ Try the live digital-twin demo</b></a> &nbsp;·&nbsp;
  <a href="showcase/SMART-WATER-LOOP_final_deck.pdf"><b>📑 Final pitch deck (PDF)</b></a>
</p>

## The problem

A large wafer fab uses **20–38 million litres of water per day**, and a growing share of fabs sit in water-stressed regions. Vietnam is now building its first fabs. Inside a single wet-bench rinse, water quality changes second by second (dirty → transition → recoverable), yet fixed plumbing sends the **whole** rinse to treatment based on its worst-case chemistry.

> **The real question:** not *how much* water can be recovered, but **when** it becomes safe, how reliably that point can be detected, and how the system **fails safe** when it is unsure.

<p align="center"><img src="showcase/slides/slide05.png" width="75%" alt="The gap: fixed routing wastes water"></p>

## Our solution

A recipe-aware, sensor-validated loop that **diverts rinse water at the tool drain, second by second**, and reuses it in cooling towers. Nothing changes on the process tools or recipes.

<p align="center"><img src="showcase/slides/slide07.png" width="75%" alt="System flow"></p>

1. **Measure** EC, pH and flow at the drain, and read the rinse step from MES/EAP.
2. **Decide** every second with four independent checks: allowed stage → AI forecast → sensor health → engineering rules.
3. **Switch** a spring-return valve, which opens **only if every check says yes** (logic AND). The default, and the state on any fault, is treatment.
4. **Verify & reuse:** recovery tanks check each batch (TOC, silica) before the water is blended into the cooling-tower make-up.

| Decision logic | Fail-safe by design |
|---|---|
| <img src="showcase/slides/slide09.png" alt="Decide then switch"> | <img src="showcase/slides/slide18.png" alt="What if the system fails"> |

**The AI can only veto; it never opens the valve on its own.** A gradient-boosting model forecasts whether the water will stay below the limit for the next 13 s. The deterministic rules guarantee safety even with the AI removed.

## Evidence (simulation, to be validated with fab data)

| Digital twin & AI training | Proofs: safe window and what the AI adds |
|---|---|
| <img src="showcase/slides/slide12.png" alt="Digital twin"> | <img src="showcase/slides/slide13.png" alt="Proofs"> |

<p align="center"><img src="showcase/slides/slide22.png" width="75%" alt="Conclusion and roadmap"></p>

Roadmap: **physical prototype → shadow mode → controlled pilot on one HF/RCA bench cluster**, with explicit evidence gates before the AI is allowed to control a valve. Full model, assumptions and limitations are below.

## On stage

| Team on stage, Mentor Pod 4, Group 15 | Finalist award |
|---|---|
| <img src="showcase/photos/team_on_stage.jpg" alt="Team on stage"> | <img src="showcase/photos/finalist_award.jpg" alt="Finalist award"> |

**Team (Group 15):** Nguyen Hoang Lam · Nguyen Anh Tu · Tran Dinh Tuan Thinh · Pham Thanh Vinh · Le Thac Quang
**Instructor:** Ms. Tan Yih Sheng

---
<!-- ===== End of showcase block. The existing technical README continues below. ===== -->
