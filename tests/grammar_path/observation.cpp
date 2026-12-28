// Standalone model-free serializer probe. Never linked into llama-server.
#include "server-task.h"
#include "chat.cpp"
#include "sampling.cpp"
#include <iostream>

extern "C" [[noreturn]] void blocked() { std::abort(); }

int main() {
    server_task_result_cmpl_final r{};
    r.is_updated = true;
    r.verbose = true;
    r.res_type = TASK_RESPONSE_TYPE_OAI_CHAT;
    r.content.text = R"({"key":"answer","sources":["P1"],"value":"a"})";
    r.oaicompat_msg.role = "assistant";
    r.oaicompat_msg.content = "distinct parsed message";
    r.stop = STOP_TYPE_EOS;
    r.generation_params.sampling.grammar.grammar = "test grammar";
    r.response_fields = {"content", "stop_type", "stopping_word", "truncated",
                         "generation_settings/grammar", "generation_settings/grammar_lazy",
                         "generation_settings/grammar_triggers"};
    const auto result = r.to_json();
    const auto & v = result.at("__verbose");
    if (v.size() != 7 || v.at("content") != r.content.text ||
        v.at("generation_settings/grammar") != "test grammar" ||
        v.at("generation_settings/grammar_lazy") != false ||
        !v.at("generation_settings/grammar_triggers").empty() ||
        v.at("stop_type") != "eos" || v.at("stopping_word") != "" ||
        v.at("truncated") != false ||
        result.at("choices")[0]["message"]["content"] != r.oaicompat_msg.content) {
        return 1;
    }
    std::cout << "PASS\n";
}
