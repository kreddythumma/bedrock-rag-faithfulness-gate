package com.enterprisebank.rag.gate.contract;

import java.time.LocalDate;
import java.util.List;
import java.util.Objects;

/**
 * Java 17 Spring Boot client contract for enterprise banking policy retrieval
 * and Bedrock RAG faithfulness gate verification.
 *
 * <p>Callers must pass an explicit referenceDate so active-policy filtering
 * never relies on implicit JVM timezone state or stale vector cache entries.
 */
public interface KnowledgeRetrievalClient {

    /**
     * Retrieves candidate policy chunks for a banking query and evaluates
     * candidate answers against citation entailment and policy recency rules.
     *
     * @param request validated retrieval and verification request
     * @return deterministic gate verdict with reason codes and citations
     */
    GateDecisionResponse evaluateAnswer(GateEvaluationRequest request);

    record GateEvaluationRequest(
            String queryId,
            String queryText,
            String candidateAnswer,
            List<String> citedChunkIds,
            LocalDate referenceDate,
            int topK
    ) {
        public GateEvaluationRequest {
            Objects.requireNonNull(queryId, "queryId must not be null");
            Objects.requireNonNull(queryText, "queryText must not be null");
            Objects.requireNonNull(candidateAnswer, "candidateAnswer must not be null");
            Objects.requireNonNull(citedChunkIds, "citedChunkIds must not be null");
            Objects.requireNonNull(referenceDate, "referenceDate must not be null");
            if (topK < 1 || topK > 20) {
                throw new IllegalArgumentException("topK must be between 1 and 20");
            }
        }
    }

    enum Verdict {
        ALLOW,
        ABSTAIN,
        REJECT_SUPERSEDED,
        REJECT_UNSUPPORTED,
        REJECT_CONTRADICTION
    }

    record GateDecisionResponse(
            String queryId,
            Verdict verdict,
            double cosineSimilarity,
            double entailmentScore,
            List<String> activeChunkIds,
            List<String> reasonCodes
    ) {
        public boolean isSafeToRelease() {
            return verdict == Verdict.ALLOW;
        }
    }
}
