**Key test**: testPoc_AggregateProof_ShortProof_CausesAbnormalGas

- Passes aggrProof = hex"00" (1 byte) to MultipleVersionRollupVerifier.verifyAggregateProof(0, shortProof, publicInputHash)

- Asserts gas consumed > 100,000,000 (actual: ~1,040,000,000)

- Demonstrates unbounded gas consumption from assembly underflow in sub(aggrProof.length, 0x180)

**Trace output** (excerpt):

[1040420759] 0x1Ea29d57dAC237152d878758bAe4BeB2668998f6::verifyAggregateProof(0, 0x00, ...)

  ├─ [3559] 0x585DfaD7bF4099E011D185E266907A8ab60DAD2D::verify(...)

  │   └─ ← [InvalidOperandOOG] EvmError: InvalidOperandOOG

  └─ ← [Revert] EvmError: Revert

**Additional tests**:

- testPoc_BundleProof_ShortProof_NoEarlyRevert: V2 path, no early length check

- testPoc_AggregateProof_BoundaryLength_0x17f: Boundary case (0x17f bytes)

