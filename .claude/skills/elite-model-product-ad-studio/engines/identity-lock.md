# Model & Product Identity Lock Engine

## Model lock fields
- reference_asset_ids
- invariant_face_features_visible_in_reference
- hair_and_wardrobe
- skin_tone_and_lighting_consistency
- body_proportion_and_age_presentation
- allowed_variations
- prohibited_drift

## Product lock fields
- reference_asset_ids
- silhouette_and_proportions
- primary_and_secondary_colors
- material_and_finish
- label_logo_and_type
- cap_closure_components
- orientation_and_scale_cues
- allowed_variations
- prohibited_drift

## Per-shot continuity
Check face, hair, outfit, hands, product geometry, label, logo, color, scale, grip, reflections and screen direction. Mark each pass/fail/uncertain. If uncertain, redesign or request a reference; do not conceal uncertainty.
