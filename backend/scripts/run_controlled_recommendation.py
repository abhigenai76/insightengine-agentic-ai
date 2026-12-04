import json
import sys
from app.db.session import _require_session_factory
from app.models.decision import Decision
from app.models.simulation import Simulation
from app.agents.recommendation import synthesize_decision_recommendation

def run_controlled_live_recommendation():
    SessionLocal = _require_session_factory()
    db = SessionLocal()
    try:
        # 1. Locate the controlled decision
        decision = db.query(Decision).filter(Decision.id == "DEC-30F84827").first()
        if not decision:
            # Fallback search by title
            decision = db.query(Decision).filter(
                Decision.title.like("%Evaluate Walmart's FY2024%")
            ).first()
        
        if not decision:
            print("ERROR: Controlled Walmart Decision not found!")
            sys.exit(1)

        print(f"Located Controlled Decision: {decision.id} - '{decision.title}'")
        print(f"User ID: {decision.user_id}, Status: {decision.status}")

        # Check existing simulations
        sims = db.query(Simulation).filter(Simulation.decision_id == decision.id).all()
        print(f"Found {len(sims)} associated simulation(s): {[s.id for s in sims]}")

        # 2. Execute live recommendation synthesis
        print("\nExecuting Phase 5 Recommendation Synthesis...")
        rec = synthesize_decision_recommendation(
            decision_id=decision.id,
            user_id=decision.user_id,
            db=db,
            include_simulations=True,
        )

        print("\n=======================================================")
        print(" CONTROLLED LIVE RECOMMENDATION SYNTHESIS COMPLETED")
        print("=======================================================")
        print(f"Recommendation ID:     {rec.id}")
        print(f"Decision ID:           {rec.decision_id}")
        print(f"Confidence Level:      {rec.confidence_level}")
        print(f"Confidence Score:      {rec.confidence_score} / 100")
        print(f"Evidence Coverage:     {rec.evidence_coverage_pct}%")
        print(f"Methodology Version:   {rec.methodology_version}")
        print(f"\nRecommendation Summary:\n{rec.recommendation_summary}")

        print(f"\nSupporting Factors ({len(rec.supporting_factors)}):")
        for sf in rec.supporting_factors:
            print(f"  + {sf}")

        print(f"\nCounterarguments / Evidence Gaps ({len(rec.counterarguments)}):")
        for ca in rec.counterarguments:
            print(f"  - {ca}")

        print(f"\nOptions ({len(rec.options)}):")
        for opt in rec.options:
            primary_tag = "[PRIMARY]" if opt.is_recommended else "[ALTERNATIVE]"
            print(f"\n--- {primary_tag} Option: {opt.option_id} - {opt.title} ---")
            score_disp = f"{opt.composite_score:.1f} / 100" if getattr(opt, "composite_score", None) is not None and getattr(opt, "score_status", None) != "WITHHELD" else "Score withheld"
            print(f"Total Deterministic Score: {score_disp} (Rank {opt.rank})")
            print(f"Rationale: {opt.rationale}")
            print(f"Required Actions ({len(opt.required_actions)}):")
            for act in opt.required_actions:
                print(f"  * {act}")
            if opt.simulation_reference:
                print(f"Simulation Reference: {json.dumps(opt.simulation_reference)}")
            
            print(f"Criteria Scores ({len(opt.criterion_results)}):")
            for cs in opt.criterion_results:
                print(f"  - {cs.criterion_name:<25}: Raw={cs.raw_score:5.1f} | Weighted={cs.weighted_score:5.1f} | Provenance={cs.provenance}")

        print(f"\nRisks ({len(rec.risks)}):")
        for r in rec.risks:
            print(f"  [{r.severity:<8}] ({r.category}) {r.description}")
            print(f"             Mitigation: {r.mitigation}")
            if r.evidence_gap:
                print(f"             Gap: {r.evidence_gap}")

        print(f"\nEvidence Citations ({len(rec.evidence_items)}):")
        for ev in rec.evidence_items:
            print(f"  [{ev.domain}] {ev.citation} ({ev.provenance_class})")

    finally:
        db.close()

if __name__ == "__main__":
    run_controlled_live_recommendation()
