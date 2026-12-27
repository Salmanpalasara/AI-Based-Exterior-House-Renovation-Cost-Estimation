# Assumptions & Limitations

1. **Single 2D Photograph Constraints**: A photograph flattens 3D geometry into 2D pixels. Actual wall widths, heights, balcony depths, and recessed/hidden surfaces cannot be measured reliably from pixels alone. Camera tilt, lens distortion, and varying depth planes introduce measurement error.
2. **Default Dimension Assumptions**: If a user skips entering tape measurements or a reference scale, default residential exterior assumptions are applied and explicitly labeled `Assumption-based estimate`.
3. **Non-Semantic Segmentation**: SAM (Segment Anything Model) and the OpenCV GrabCut fallback generate region boundaries without inherent architectural understanding; users must assign and confirm labels such as wall, balcony, window, or parapet.
4. **Visual Preview Limitations**:
   - **Mask-Based Material Overlay (Approach A)** preserves original lighting, shadows, and pixels outside selected masks, but does not synthesize true 3D brick relief or specular window reflections. It is a visual approximation.
   - **AI Image-to-Image / Inpainting (Approach B)** may alter window shapes, proportions, or architectural details even with geometry-preserving prompts. Results are conceptual previews only.
5. **Sample Pricing**: Seeded material prices, coverage rates, wastage percentages, and labour rates are illustrative sample rates in INR. Real construction budgets vary by brand, region, scaffolding, putty/primer preparation, taxes, and contractor quotes.
6. **Project Scope**: Designed strictly for preliminary planning of residential low-rise building exteriors. Interior design, structural engineering, waterproofing certification, and legally binding quotes are outside scope.
