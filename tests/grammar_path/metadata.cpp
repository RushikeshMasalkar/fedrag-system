// Expose the pinned file-local metadata reader without initializing a context.
#include "common.cpp"

void sampling_defaults(const llama_model * model, common_params_sampling & params) {
    common_init_sampler_from_model(model, params);
    const auto * vocab = llama_model_get_vocab(model);
    for (llama_token id = 0; id < llama_vocab_n_tokens(vocab); ++id) {
        if (llama_vocab_is_eog(vocab, id)) {
            params.logit_bias_eog.push_back({id, -INFINITY});
        }
    }
}
