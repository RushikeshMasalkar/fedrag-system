// Inspect native constraints without an inference context or model-generated logits.
#include "models/models.h"
#include "server-schema.h"
#include "server-common.h"
#include "server-task.h"
// Include these units once to inspect the selected handler and private grammar mask.
#include "chat.cpp"
#include "sampling.cpp"
#include "hash/hash.h"
#include <iostream>
#include <cmath>
#include <stdexcept>

void sampling_defaults(const llama_model *, common_params_sampling &);
extern "C" [[noreturn]] void blocked() { std::abort(); }
static void require(bool ok, const char * error) {
    if (!ok) { std::cerr << error << "\n"; throw std::runtime_error(error); }
}

// Apply the sampler's actual post-prefill mask to a fixed candidate, never sample.
static bool allowed(llama_sampler * g, llama_token id) {
    llama_token_data item{id, 0.0f, 0.0f};
    llama_token_data_array items{&item, 1, -1, false};
    llama_sampler_apply(g, &items);
    return std::isfinite(item.logit);
}

static int classify(llama_sampler * sampler, const llama_vocab * v, const std::string & text) {
    std::unique_ptr<llama_sampler,decltype(&llama_sampler_free)> g(
        llama_sampler_clone(sampler), llama_sampler_free);
    auto ids = common_tokenize(v, text, false, false);
    require(!ids.empty(), "empty tokenization");
    for (const auto id : ids) {
        if (!allowed(g.get(), id)) return 0;
        llama_sampler_accept(g.get(), id);
    }
    return allowed(g.get(), llama_vocab_eos(v)) ? 2 : 1;
}

int main(int argc, char ** argv) try {
    require(argc==2,"need verified GGUF");
    common_log_set_verbosity_thold(-1);
    llama_log_set([](ggml_log_level,const char *,void *){},nullptr);
    auto mp = llama_model_default_params();
    mp.vocab_only = true;
    mp.no_alloc = true;
    mp.load_mode = LLAMA_LOAD_MODE_NONE;
    mp.n_gpu_layers = 0;
    std::vector<std::string> splits;
    llama_model_loader ml(nullptr,nullptr,nullptr,argv[1],splits,nullptr,mp.load_mode,
                          false,true,false,nullptr,nullptr);
    require(ml.get_arch()==LLM_ARCH_QWEN3,"architecture");
    llama_model_qwen3 model(mp);
    model.arch = ml.get_arch();
    model.hparams.vocab_only = true;
    model.load_hparams(ml);
    model.load_vocab(ml);
    auto * v = llama_model_get_vocab(&model);
    require(llama_vocab_is_eog(v,llama_vocab_eos(v)), "termination");
    auto tmpl = common_chat_templates_init(&model, "");
    auto * embedded = llama_model_chat_template(&model,nullptr);
    require(embedded && *embedded && tmpl->template_default->src == embedded, "template");
    require(!tmpl->template_tool_use, "unexpected tool template");
    require(!tmpl->template_default->params_init && tmpl->template_default->analysis, "not autoparser");
    common_params base;
    sampling_defaults(&model, base.sampling);
    require(!base.sampling.ignore_eos && !base.force_pure_content_parser, "unexpected defaults");
    base.cache_prompt = false;
    base.cache_ram_mib = 0;
    base.cache_ram_explicit = true;
    base.n_ctx = 2048;
    base.n_parallel = 1;
    base.use_jinja = true;
    base.enable_reasoning = 0;
    base.default_template_kwargs["enable_thinking"] = "false";
    server_chat_params opt{true,base.prefill_assistant,base.reasoning_format,base.default_template_kwargs,
        std::move(tmpl),false,false,false,false,base.sampling.reasoning_budget_tokens,
        base.sampling.reasoning_budget_message,base.media_path,base.media_allow_private_urls,
        base.force_pure_content_parser,base.sampling.json_schema};
    std::string line;
    int total = 0;
    std::map<int,std::string> prompts, grammars;
    std::map<int,llama_tokens> tokens;
    for (int n = 1; n <= 5; ++n) for (int arm : {0,1,0,1,0,1}) {
        require(bool(std::getline(std::cin,line)), "missing request");
        auto body = common_json::parse(line);
        std::vector<raw_buffer> files;
        common_chat_session session;
        auto data = oaicompat_chat_params_parse(v,body,opt,files,session);
        require(files.empty() && session.has_template(), "session");
        server_task task(SERVER_TASK_TYPE_COMPLETION);
        task.tokens = tokenize_chat_prompt(v,nullptr,session,files,base.chat_input_special,{});
        task.params = server_schema::eval_llama_cmpl_schema(v, base, base.sampling.logit_bias_eog, data);
        task.apply_chat_session(session);
        auto & p = task.params.sampling;
        const auto & grammar = common_grammar_value(p.grammar);
        require(!grammar.empty() && grammar == session.grammar() && !p.grammar_lazy &&
                p.grammar_triggers.empty() && grammar.find("%llguidance") != 0, "grammar");
        require(!task.params.cache_prompt && p.temp==0 && task.params.n_predict==256, "config");
        std::unique_ptr<common_sampler,decltype(&common_sampler_free)> s(
            common_sampler_init(&model,p), common_sampler_free);
        require(s && grammar_should_apply(s.get()) && s->grmr,"inactive");
        auto prompt = session.prompt().str();
        auto ids = task.tokens.get_tokens();
        require(!ids.empty() && ids.size()<=1760,"budget");
        require(p.grammar.type == COMMON_GRAMMAR_TYPE_TOOL_CALLS &&
                !p.backend_sampling && task.need_sampling(), "handoff");
        require(prompts.emplace(n,prompt).first->second == prompt, "rendering mismatch");
        require(tokens.emplace(n,ids).first->second == ids, "token mismatch");
        const int index = 2*n + arm;
        require(grammars.emplace(index,grammar).first->second == grammar, "state leaked");
        if (arm) require(grammars.at(index-1)!=grammar, "same grammar");
        // The fit endpoints receive messages only, then use add_special and parse_special.
        common_chat_session fit;
        common_json messages = {{"messages",body.at("messages")}};
        const auto rendered = oaicompat_chat_params_parse(v,messages,opt,files,fit);
        require(rendered.at("prompt")==prompt, "fit prompt");
        require(tokenize_mixed(v,rendered.at("prompt"),true,true)==ids, "fit tokens");
        require(bool(std::getline(std::cin,line)), "missing cases");
        const auto checks = common_json::parse(line);
        require(checks.size()==91, "case count");
        for (const auto & check : checks) {
            require(classify(s->grmr,v,check.at(0).get<std::string>()) == check.at(1).get<int>(),
                    "unexpected candidate mask");
            ++total;
        }
    }
    require(!std::getline(std::cin,line), "extra input");
    require(total==2730 && grammars.size()==10, "incomplete");
    for (const auto & entry : grammars) {
        const auto & bytes = entry.second;
        std::cout << hash_sha256_hex(bytes.data(),bytes.size()) << "\n";
    }
    return 0;
} catch (const std::exception &) {
    std::cerr<<"gate failure\n";
    return 1;
}
