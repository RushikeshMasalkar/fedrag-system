# Run via verify.py on a temporary copy of the pinned CPU sources.
inputs := $(wildcard common/jinja/*.cpp common/parsers/*.cpp common/chat-*.cpp \
                     ggml/src/*.cpp ggml/src/*.c src/*.cpp) \
          src/models/qwen3.cpp tools/mtmd/mtmd-helper-gen.cpp \
          vendor/hash/hash.cpp vendor/hash/sha256/sha256.c \
          tools/server/server-common.cpp tools/server/server-schema.cpp tools/server/server-task.cpp \
          $(addprefix common/,log.cpp json.cpp json-schema.cpp json-schema-to-grammar.cpp \
                              peg-parser.cpp trie.cpp unicode.cpp reasoning-budget.cpp fit.cpp) \
          metadata.cpp build-info.cpp gate.cpp
flags := -O0 -ffunction-sections -fdata-sections -pthread -I. -Iinclude -Icommon -Isrc \
         -Isrc/models -Iggml/include -Iggml/src -Ivendor -Ivendor/hash -Itools/mtmd -Itools/server -D_GNU_SOURCE

# No media or remote loads. Any accidental dispatch to these paths aborts.
blocked := mtmd_bitmap_free mtmd_helper_bitmap_init_from_buf mtmd_helper_video_free \
           mtmd_input_chunk_copy mtmd_input_chunk_free mtmd_input_chunk_get_n_tokens \
           mtmd_input_chunk_get_tokens_text mtmd_input_chunk_get_type mtmd_input_chunks_free \
           mtmd_input_chunks_get mtmd_input_chunks_init mtmd_input_chunks_size mtmd_tokenize_from_parts

gate: $(inputs:%=%.o)
	$(eval remote := $(shell nm -u tools/server/server-common.cpp.o | awk '/hosted_at|common_remote_get_content/{print $$2}'))
	g++ -pthread -Wl,--gc-sections -Wl,-u,blocked $^ -ldl -o $@ \
	    $(foreach symbol,$(blocked) $(remote),-Wl,--defsym=$(symbol)=blocked)
%.cpp.o: %.cpp
	g++ -std=c++17 $(flags) -c $< -o $@
%.c.o: %.c
	gcc -std=c11 $(flags) -c $< -o $@
