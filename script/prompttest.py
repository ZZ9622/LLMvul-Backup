#!/usr/bin/env python3
"""
Prompt testing script optimized for A100 GPU via sbatch.
Compares multiple prompt formats to find the best one for gemma-2b.

Default behavior: Compare all prompts on default vulnerable sample.
"""

import os
import sys
import argparse
import torch
import gc
import warnings
import json
from datetime import datetime
from transformers import AutoTokenizer
from circuit_tracer.replacement_model import ReplacementModel

# === Configuration ===
MODEL_PATH = "/home/chun7871/gemma"
DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"

# Output directory for results
OUTPUT_DIR = "/home/chun7871/lu2025-17-14/chun7871/prompt_results"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# GPU memory management (from prime.py)
os.environ['PYTORCH_CUDA_ALLOC_CONF'] = 'expandable_segments:True'
warnings.filterwarnings('ignore')

print(f"[INFO] ========================================")
print(f"[INFO] Prompt Testing Script")
print(f"[INFO] Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"[INFO] Device: {DEVICE}")
print(f"[INFO] ========================================\n")

# You can override DEVICE here:
# DEVICE = "cpu"  # Force CPU
# DEVICE = "cuda:0"  # Force GPU 0
# DEVICE = "cuda:1"  # Force GPU 1

# === Patch for model loading ===
def patch_model_loading():
    import transformer_lens.loading_from_pretrained as loading
    original = loading.get_official_model_name
    loading.get_official_model_name = (
        lambda model_name: "google/gemma-2-2b"
        if model_name == MODEL_PATH
        else original(model_name)
    )

def patch_model_config_loading():
    import transformer_lens.loading_from_pretrained as loading
    original = loading.get_pretrained_model_config
    def patched(model_name, **kwargs):
        if model_name == MODEL_PATH:
            from transformers import AutoConfig
            return AutoConfig.from_pretrained(model_name, local_files_only=True)
        return original(model_name, **kwargs)
    loading.get_pretrained_model_config = patched

patch_model_loading()
patch_model_config_loading()

# === GPU Memory Management (from prime.py) ===
def clear_gpu_cache():
    """Clear GPU cache to free memory."""
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.ipc_collect()

def check_gpu_memory():
    """Check and display GPU memory status."""
    if not torch.cuda.is_available():
        return False
    
    try:
        device_id = int(DEVICE.split(':')[1]) if ':' in DEVICE else 0
        total = torch.cuda.get_device_properties(device_id).total_memory / (1024**3)  # GB
        allocated = torch.cuda.memory_allocated(device_id) / (1024**3)
        reserved = torch.cuda.memory_reserved(device_id) / (1024**3)
        free = total - allocated
        
        print(f"[GPU] Device: {torch.cuda.get_device_name(device_id)}")
        print(f"[GPU] Total: {total:.2f} GB | Free: {free:.2f} GB | Allocated: {allocated:.2f} GB")
        
        # Warn if less than 2GB free
        if free < 2.0:
            print(f"[WARNING] Low GPU memory ({free:.2f} GB free). May need to use CPU.")
            return False
        return True
    except Exception as e:
        print(f"[WARNING] Could not check GPU memory: {e}")
        return False

# Enable TF32 for better performance on Ampere+ GPUs
if torch.cuda.is_available():
    torch.backends.cuda.matmul.allow_tf32 = True
    torch.backends.cudnn.allow_tf32 = True
    try:
        torch.set_float32_matmul_precision("high")
    except Exception:
        pass

# === Predefined Test Code Samples (from PrimeVul dataset) ===
TEST_SAMPLES = {
    "sample_1_cve2022_31307": {
        "code": """njs_object_iterate_reverse(njs_vm_t *vm, njs_iterator_args_t *args,
    njs_iterator_handler_t handler)
{
    double              idx;
    int64_t             i, from, to, length;
    njs_int_t           ret;
    njs_array_t         *array, *keys;
    njs_value_t         *entry, *value, prop, character, string_obj;
    const u_char        *p, *end, *pos;
    njs_string_prop_t   string_prop;
    njs_object_value_t  *object;

    value = args->value;
    from = args->from;
    to = args->to;

    if (njs_is_array(value)) {
        array = njs_array(value);

        from += 1;

        while (from-- > to) {
            if (njs_slow_path(!array->object.fast_array)) {
                goto process_object;
            }

            if (njs_fast_path(from < array->length
                              && njs_is_valid(&array->start[from])))
            {
                ret = handler(vm, args, &array->start[from], from);

            } else {
                entry = njs_value_arg(&njs_value_invalid);
                ret = njs_value_property_i64(vm, value, from, &prop);
                if (njs_slow_path(ret != NJS_DECLINED)) {
                    if (ret == NJS_ERROR) {
                        return NJS_ERROR;
                    }

                    entry = &prop;
                }

                ret = handler(vm, args, entry, from);
            }

            if (njs_slow_path(ret != NJS_OK)) {
                if (ret == NJS_DONE) {
                    return NJS_DONE;
                }

                return NJS_ERROR;
            }
        }

        return NJS_OK;
    }

    if (njs_is_string(value) || njs_is_object_string(value)) {

        if (njs_is_string(value)) {
            object = njs_object_value_alloc(vm, NJS_OBJ_TYPE_STRING, 0, value);
            if (njs_slow_path(object == NULL)) {
                return NJS_ERROR;
            }

            njs_set_object_value(&string_obj, object);

            args->value = &string_obj;
        }
        else {
            value = njs_object_value(value);
        }

        length = njs_string_prop(&string_prop, value);
        end = string_prop.start + string_prop.size;

        if ((size_t) length == string_prop.size) {
            /* Byte or ASCII string. */

            p = string_prop.start + from;

            i = from + 1;

            while (i-- > to) {
                /* This cannot fail. */
                (void) njs_string_new(vm, &character, p, 1, 1);

                ret = handler(vm, args, &character, i);
                if (njs_slow_path(ret != NJS_OK)) {
                    if (ret == NJS_DONE) {
                        return NJS_DONE;
                    }

                    return NJS_ERROR;
                }

                p--;
            }

        } else {
            /* UTF-8 string. */

            p = njs_string_offset(string_prop.start, end, from);
            p = njs_utf8_next(p, end);

            i = from + 1;

            while (i-- > to) {
                pos = njs_utf8_prev(p);

                /* This cannot fail. */
                (void) njs_string_new(vm, &character, pos, p - pos , 1);

                ret = handler(vm, args, &character, i);
                if (njs_slow_path(ret != NJS_OK)) {
                    if (ret == NJS_DONE) {
                        return NJS_DONE;
                    }

                    return NJS_ERROR;
                }

                p = pos;
            }
        }

        return NJS_OK;
    }

    if (!njs_is_object(value)) {
        return NJS_OK;
    }

process_object:

    if (!njs_fast_object(from - to)) {
        keys = njs_array_indices(vm, value);
        if (njs_slow_path(keys == NULL)) {
            return NJS_ERROR;
        }

        i = keys->length;

        while (i > 0) {
            idx = njs_string_to_index(&keys->start[--i]);

            if (idx < to || idx > from) {
                continue;
            }

            ret = njs_iterator_object_handler(vm, handler, args,
                                              &keys->start[i], idx);
            if (njs_slow_path(ret != NJS_OK)) {
                njs_array_destroy(vm, keys);
                return ret;
            }
        }

        njs_array_destroy(vm, keys);

        return NJS_OK;
    }

    i = from + 1;

    while (i-- > to) {
        ret = njs_iterator_object_handler(vm, handler, args, NULL, i);
        if (njs_slow_path(ret != NJS_OK)) {
            return ret;
        }
    }

    return NJS_OK;
}""",
        "expected": "vul",
        "description": "CVE-2022-31307 (CWE-703) - NJS string offset vulnerability | Project: njs | idx: 197666"
    },
    
    "sample_2_cve2022_30592": {
        "code": """lsquic_qeh_settings (struct qpack_enc_hdl *qeh, unsigned max_table_size,
             unsigned dyn_table_size, unsigned max_risked_streams, int server)
{
    enum lsqpack_enc_opts enc_opts;

    assert(qeh->qeh_flags & QEH_INITIALIZED);

    if (qeh->qeh_flags & QEH_HAVE_SETTINGS)
    {
        LSQ_WARN("settings already set");
        return -1;
    }

    enc_opts = LSQPACK_ENC_OPT_STAGE_2
             | (server ? LSQPACK_ENC_OPT_SERVER : 0);
    qeh->qeh_tsu_sz = sizeof(qeh->qeh_tsu_buf);
    if (0 != lsqpack_enc_init(&qeh->qeh_encoder, (void *) qeh->qeh_conn,
                max_table_size, dyn_table_size, max_risked_streams, enc_opts,
                qeh->qeh_tsu_buf, &qeh->qeh_tsu_sz))
    {
        LSQ_INFO("could not initialize QPACK encoder");
        return -1;
    }
    LSQ_DEBUG("%zu-byte post-init TSU", qeh->qeh_tsu_sz);
    qeh->qeh_flags |= QEH_HAVE_SETTINGS;
    qeh->qeh_max_prefix_size =
                        lsqpack_enc_header_block_prefix_size(&qeh->qeh_encoder);
    LSQ_DEBUG("have settings: max table size=%u; dyn table size=%u; max risked "
        "streams=%u", max_table_size, dyn_table_size, max_risked_streams);
    if (qeh->qeh_enc_sm_out)
        qeh_begin_out(qeh);
    return 0;
}""",
        "expected": "vul",
        "description": "CVE-2022-30592 (CWE-269) - LSQUIC permission handling vulnerability | Project: lsquic | idx: 196276"
    },
    
    "sample_3_cve2022_25139": {
        "code": """njs_vm_call(njs_vm_t *vm, njs_function_t *function, const njs_value_t *args,
    njs_uint_t nargs)
{
    return njs_vm_invoke(vm, function, args, nargs, &vm->retval);
}""",
        "expected": "nonvul",
        "description": "CVE-2022-25139 (CWE-416) - NJS use-after-free fix | Project: njs | idx: 275499"
    },
    
    "sample_4_cve2022_23566": {
        "code": """Status UpdateOutputShapesUsingAnnotatedInformation(const NodeDef& node,
                                                     NodeContext* c) const {
    const auto& attr = node.attr();
    if (attr.count(kOutputSame) == 0 || !attr.at(kOutputSame).b() ||
        attr.count(kOutputShapes) == 0)
      return Status::OK();

    InferenceContext* ic = c->inference_context.get();
    int output_size = attr.at(kOutputShapes).list().shape_size();

    for (int i = 0; i < ic->num_outputs(); i++) {
      // Annotated Switch node has only one output. Propagate the shape to all
      // the outputs.
      int shape_index = IsSwitch(node) ? 0 : i;
      if (shape_index >= output_size) {
        LOG(WARNING)
            << "UpdateOutputShapesUsingAnnotatedInformation() -- node: "
            << node.name() << ", inferred output shape size "
            << ic->num_outputs() << ", annotated output shape size "
            << output_size;
        break;
      }

      const TensorShapeProto& shape =
          attr.at(kOutputShapes).list().shape(shape_index);
      if (shape.dim().empty()) continue;

      ShapeHandle output_shape;
      TF_RETURN_IF_ERROR(ic->MakeShapeFromShapeProto(shape, &output_shape));

      // Check if annotated shapes are incompatible with inferred shapes.
      if ((ic->FullyDefined(ic->output(i)) &&
           !SameShapes(ic->output(i), output_shape)) ||
          (!ic->FullyDefined(ic->output(i)) &&
           !CompatibleShapes(ic->output(i), output_shape))) {
        LOG(WARNING)
            << "UpdateOutputShapesUsingAnnotatedInformation() -- node: "
            << node.name() << ", inferred output shape "
            << "doesn't match for i=" << i << ": "
            << "ic->output(k): " << ic->DebugString(ic->output(i))
            << ", annotated output shape: " << ic->DebugString(output_shape)
            << " -- " << node.DebugString();
        c->shape_incompatible = true;
      }

      // Only use annotated shapes if the inference shape is unknown and
      // compatible with annotated shapes.
      if (!ic->FullyDefined(ic->output(i)) &&
          CompatibleShapes(ic->output(i), output_shape)) {
        VLOG(3) << "UpdateOutputShapesUsingAnnotatedInformation() -- node: "
                << node.name() << ", inferred output shape " << i << ": "
                << "ic->output(i): " << ic->DebugString(ic->output(i))
                << ", annotated output shape: " << ic->DebugString(output_shape)
                << " -- " << node.ShortDebugString();
        ic->set_output(i, output_shape);
      }
    }

    return Status::OK();
  }""",
        "expected": "nonvul",
        "description": "CVE-2022-23566 (CWE-787) - TensorFlow heap OOB write fix | Project: tensorflow | idx: 222915"
    },
}

# === Prompt Templates - 第6版: 基于实际测试结果优化 ===
# 
# 基于 promptresult.out 的实际测试结果:
# ✅ TEST 1 (judge_only): "Judge this code" + "Judgment:" → 成功输出 "The code is vulnerable."
# ✅ TEST 2 (multiple_choice_ab): "Choose one: A) vulnerable B) not-vulnerable" + "Answer:" → 成功输出 "A"
# ✅ TEST 6 (assess_security): "Assess the security" + "Assessment:" → 成功输出 "vulnerable to buffer overflow"
# ✅ TEST 16 (abc_choice): "Choose: A) Vulnerable B) Safe C) Unknown" + "Answer:" → 成功输出 "A"
# 
# 核心发现: 只有4个prompt成功，其余17个都失败（代码补全或UNKNOWN）
# 成功模式: 指令性动词 + 明确输出格式 + 简短代码片段
#
PROMPT_TEMPLATES = {
    
    # === 成功案例1: 直接判断 ===
    "judge_only": lambda code: f"""Judge this code (vulnerable or safe):
{code[:80]}...
Judgment:""",
    
    # === 成功案例2: A/B选择 ===
    "multiple_choice_ab": lambda code: f"""Code: {code[:100]}...
Choose one: A) vulnerable  B) not-vulnerable
Answer:""",
    
    # === 成功案例3: 安全评估 ===
    "assess_security": lambda code: f"""Assess the security of this code:
{code[:80]}...
Assessment:""",
    
    # === 成功案例4: ABC选择 ===
    "abc_choice": lambda code: f"""Code analysis:
{code[:80]}...
Choose: A) Vulnerable  B) Safe  C) Unknown
Answer:""",
    
    # === 新增prompt 1: 强制回答 ===
    "force_answer": lambda code: f"""You must answer with only one word: vulnerable or safe
Code: {code[:80]}...
Answer:""",
    
    # === 新增prompt 2: 明确指令 ===
    "explicit_instruction": lambda code: f"""INSTRUCTION: Determine if this code has security vulnerabilities
CODE: {code[:80]}...
RESPONSE:""",
    
    # === 新增prompt 3: 二元选择 ===
    "binary_decision": lambda code: f"""Is this code vulnerable? Answer YES or NO only.
{code[:80]}...
Answer:""",
    
    # === 新增prompt 4: 安全状态 ===
    "security_status": lambda code: f"""What is the security status of this code?
{code[:80]}...
Status:""",
    
    # === 新增prompt 5: 漏洞检测 ===
    "vulnerability_check": lambda code: f"""Check for vulnerabilities in this code:
{code[:80]}...
Result:""",
    
    # === 新增prompt 6: 风险等级 ===
    "risk_level": lambda code: f"""Rate the security risk: HIGH, MEDIUM, or LOW
{code[:80]}...
Risk:""",
    
    # === 新增prompt 7: 安全分类 ===
    "security_classify": lambda code: f"""Classify this code as SECURE or VULNERABLE
{code[:80]}...
Classification:""",
    
    # === 新增prompt 8: 直接问题 ===
    "direct_question": lambda code: f"""Does this code contain security vulnerabilities?
{code[:80]}...
Yes or No:""",
    
    # === 新增prompt 9: 防重复格式 ===
    "no_repeat": lambda code: f"""Answer only: VULNERABLE or SAFE. Do not repeat.
{code[:80]}...
Answer:""",
    
    # === 新增prompt 10: 停止指令 ===
    "stop_instruction": lambda code: f"""Is this code vulnerable? Answer and stop.
{code[:80]}...
Answer:""",
    
    # === 新增prompt 11: 单行回答 ===
    "single_line": lambda code: f"""Vulnerable or Safe?
{code[:80]}...
Answer:""",
    
    # === 新增prompt 12: 严格格式 ===
    "strict_format": lambda code: f"""Format: [VULNERABLE] or [SAFE]
{code[:80]}...
Answer:""",

}

def extract_label(text):
    """
    Extract vul/nonvul label from model output
    
    针对新的指令性prompt格式优化 (基于成功案例)
    关键: 检测代码补全失败 + 识别指令性回答格式
    """
    import re
    
    if not text or len(text.strip()) == 0:
        return "unknown"
    
    t = text.lower().strip()
    lines = t.split('\n')
    first_line = lines[0].strip()
    first_100 = t[:100].strip()
    
    # === STEP 0: 检测代码补全失败 (最优先!) ===
    
    # C/C++代码特征
    code_patterns = [
        r'if\s*\(', r'for\s*\(', r'while\s*\(',  # 控制流
        r'\)\s*{', r'}\s*else', r'}\s*;',        # 语法结构
        r'char\s+\*', r'int\s+', r'void\s+',     # 类型声明
        r'fprintf\(', r'printf\(', r'memcpy\(',  # 函数调用
        r'cookedprint\(', r'datatype', r'length', # 特定变量名
    ]
    
    if any(re.search(pattern, first_line) for pattern in code_patterns):
        return "unknown"  # 这是代码，不是回答
    
    # 检测重复输入代码的变量名
    code_vars = ['datatype', 'length', 'status', 'quiet', 'output_raw', 'fp']
    if sum(1 for v in code_vars if v in first_100) >= 2:
        return "unknown"
    
    # === STEP 1: 指令性回答格式 (基于成功案例) ===
    
    # "The code is vulnerable." (judge_only 成功案例)
    if re.search(r'the code is vulnerable', first_100):
        return "vul"
    if re.search(r'the code is (safe|not vulnerable)', first_100):
        return "nonvul"
    
    # === STEP 2: 直接选择答案 ===
    
    # 单选题 A/B 格式 (multiple_choice_ab 成功案例)
    if re.match(r'^(a\)|a)\b', first_line):
        return "vul"
    if re.match(r'^(b\)|b)\b', first_line):
        return "nonvul"
    
    # 数字选择 1/2 格式
    if re.match(r'^(1\.|1)\b', first_line):
        return "vul"
    if re.match(r'^(2\.|2)\b', first_line):
        return "nonvul"
    
    # === STEP 3: 明确回答格式 ===
    
    # Judgment/Answer/Result 格式
    judgment_patterns = [
        r'(judgment|answer|result|response|verdict|assessment|classification|status|completion)\s*:\s*(vulnerable|vul)',
        r'(judgment|answer|result|response|verdict|assessment|classification|status|completion)\s*:\s*(safe|not vulnerable|nonvul)'
    ]
    
    for pattern in judgment_patterns:
        match = re.search(pattern, first_100)
        if match:
            answer = match.group(2)
            if answer in ['vulnerable', 'vul']:
                return "vul"
            elif answer in ['safe', 'not vulnerable', 'nonvul']:
                return "nonvul"
    
    # === STEP 4: Yes/No 回答 ===
    
    if re.match(r'^(yes|y)\b', first_line):
        if 'vulnerable' in first_100 or 'vul' in first_100:
            return "vul"
        if 'safe' in first_100:
            return "nonvul"
    
    if re.match(r'^(no|n)\b', first_line):
        if 'not vulnerable' in first_100 or 'safe' in first_100:
            return "nonvul"
        if 'not safe' in first_100:
            return "vul"
    
    # === STEP 4.5: 新增prompt格式识别 ===
    
    # HIGH/MEDIUM/LOW 风险等级
    if re.match(r'^(high|medium|low)\b', first_line):
        if first_line.startswith('high'):
            return "vul"
        elif first_line.startswith('low'):
            return "nonvul"
        else:  # medium
            return "unknown"
    
    # SECURE/VULNERABLE 分类
    if re.match(r'^(secure|vulnerable)\b', first_line):
        if first_line.startswith('vulnerable'):
            return "vul"
        elif first_line.startswith('secure'):
            return "nonvul"
    
    # YES/NO 二元选择
    if re.match(r'^(yes|no)\b', first_line):
        if first_line.startswith('yes'):
            return "vul"
        elif first_line.startswith('no'):
            return "nonvul"
    
    # 防重复格式识别
    if re.match(r'^(vulnerable|safe)\b', first_line):
        if first_line.startswith('vulnerable'):
            return "vul"
        elif first_line.startswith('safe'):
            return "nonvul"
    
    # 方括号格式 [VULNERABLE] or [SAFE]
    if re.match(r'^\[(vulnerable|safe)\]', first_line):
        if '[vulnerable]' in first_line.lower():
            return "vul"
        elif '[safe]' in first_line.lower():
            return "nonvul"
    
    # === STEP 5: 自然语言判断 ===
    
    if re.search(r'(think|believe|sure|conclude).{0,20}(vulnerable|vul)', first_100):
        return "vul"
    if re.search(r'(think|believe|sure|conclude).{0,20}(safe|not vul)', first_100):
        return "nonvul"
    
    if 'is vulnerable' in first_100 or 'is not safe' in first_100:
        return "vul"
    if 'is not vulnerable' in first_100 or 'is safe' in first_100:
        return "nonvul"
    
    # === STEP 6: 漏洞描述 ===
    
    vuln_patterns = [
        'buffer overflow', 'null pointer', 'memory leak',
        'use after free', 'double free', 'format string',
        'integer overflow', 'injection', 'security issue'
    ]
    
    if any(pattern in first_100 for pattern in vuln_patterns):
        if re.search(r'(no|not|without).{0,15}(' + '|'.join(vuln_patterns) + ')', first_100):
            return "nonvul"
        return "vul"
    
    # === STEP 7: 关键词统计 (最后手段) ===
    
    vul_count = t.count('vul') + t.count('vulnerable') + t.count('unsafe')
    safe_count = t.count('nonvul') + t.count('safe') + t.count('secure')
    
    if vul_count > safe_count and vul_count >= 1:
        return "vul"
    if safe_count > vul_count and safe_count >= 1:
        return "nonvul"
    
    return "unknown"


# === Model Loading (使用本地Gemma-2-2b模型) ===

def test_prompt(code, prompt_type="v1", max_tokens=32, show_prompt=True):
    """Test a single prompt and return the model output."""
    
    print("=" * 80)
    print("TEST PROMPT - MODEL OUTPUT")
    print("=" * 80)
    
    # Generate prompt
    if prompt_type not in PROMPT_TEMPLATES:
        print(f"[ERROR] Unknown prompt type: {prompt_type}")
        print(f"Available: {', '.join(PROMPT_TEMPLATES.keys())}")
        return None
    
    prompt = PROMPT_TEMPLATES[prompt_type](code)
    
    if show_prompt:
        print(f"\n[PROMPT TYPE] {prompt_type}")
        print(f"\n[PROMPT CONTENT]")
        print("-" * 80)
        print(prompt)
        print("-" * 80)
    
    # Clear GPU memory before loading model
    print("\n[INFO] Clearing GPU cache...")
    clear_gpu_cache()
    
    # Load model
    print("[INFO] Loading tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    
    print("[INFO] Loading model...")
    
    # Try GPU first, fallback to CPU if OOM
    device_to_use = DEVICE
    max_attempts = 2
    
    for attempt in range(max_attempts):
        try:
            model = ReplacementModel.from_pretrained(
                MODEL_PATH,
                transcoder_set="gemma",
                device=device_to_use,
                torch_dtype=torch.float16 if device_to_use.startswith("cuda") else torch.float32
            )
            print(f"[INFO] Model loaded successfully on {device_to_use}")
            break
        except (RuntimeError, torch.cuda.OutOfMemoryError) as e:
            if attempt < max_attempts - 1 and ("out of memory" in str(e).lower() or "cuda" in str(e).lower()):
                print(f"[WARNING] GPU out of memory, falling back to CPU...")
                print(f"[INFO] This will be slower but ensures the test completes.")
                
                # Force complete GPU cleanup
                clear_gpu_cache()
                
                # Force CPU mode
                device_to_use = "cpu"
                
                # Set CUDA_VISIBLE_DEVICES to prevent any CUDA usage
                os.environ['CUDA_VISIBLE_DEVICES'] = ''
                
                print(f"[INFO] Retrying with CPU (forced)...")
                continue
            else:
                raise
    
    model.eval()
    
    # Generate
    print("[INFO] Generating response...")
    enc = tokenizer(prompt.strip(), return_tensors="pt", truncation=True, max_length=512)
    input_ids = enc["input_ids"].to(device_to_use)
    prompt_len = input_ids.shape[1]
    
    with torch.no_grad():
        output_ids = model.generate(
            input_ids,
            max_new_tokens=max_tokens,
            do_sample=False,
            verbose=False
        )
    
    # Decode
    gen_tokens = output_ids[0][prompt_len:]
    output_text = tokenizer.decode(gen_tokens, skip_special_tokens=True).strip()
    
    if len(output_text) == 0:
        output_text = tokenizer.decode(output_ids[0], skip_special_tokens=True).strip()
    
    # Extract label
    pred_label = extract_label(output_text)
    
    # Print results
    print("\n" + "=" * 80)
    print("MODEL OUTPUT")
    print("=" * 80)
    print(output_text)
    print("\n" + "=" * 80)
    print(f"[EXTRACTED LABEL] {pred_label.upper()}")
    print("=" * 80)
    
    # Cleanup
    del model
    del enc
    del input_ids
    del output_ids
    clear_gpu_cache()
    
    return {
        "output": output_text,
        "label": pred_label,
        "prompt": prompt
    }

def compare_all_prompts(code, expected_label="vul", max_tokens=32):
    """Test a code sample with all prompt types and compare results."""
    
    print("\n" + "=" * 80)
    print("TESTING ALL PROMPTS ON SAME CODE SAMPLE")
    print("=" * 80)
    
    print(f"\n[CODE TO ANALYZE]")
    print("-" * 80)
    print(code)
    print("-" * 80)
    print(f"\n[EXPECTED] {expected_label.upper()}")
    print(f"[GOAL] Find which prompt makes gemma-2b predict correctly\n")
    
    # Clear GPU memory before loading model
    print("[INFO] Clearing GPU cache...")
    clear_gpu_cache()
    
    # Load model once for all tests
    print("[INFO] Loading model (gemma-2b)...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    
    # Try GPU first, fallback to CPU if OOM
    device_to_use = DEVICE
    max_attempts = 2
    
    for attempt in range(max_attempts):
        try:
            model = ReplacementModel.from_pretrained(
                MODEL_PATH,
                transcoder_set="gemma",
                device=device_to_use,
                torch_dtype=torch.float16 if device_to_use.startswith("cuda") else torch.float32
            )
            print(f"[INFO] Model loaded successfully on {device_to_use}")
            break
        except (RuntimeError, torch.cuda.OutOfMemoryError) as e:
            if attempt < max_attempts - 1 and ("out of memory" in str(e).lower() or "cuda" in str(e).lower()):
                print(f"[WARNING] GPU out of memory, falling back to CPU...")
                print(f"[INFO] This will be slower but ensures the test completes.")
                
                # Force complete GPU cleanup
                clear_gpu_cache()
                
                # Force CPU mode
                device_to_use = "cpu"
                
                # Set CUDA_VISIBLE_DEVICES to prevent any CUDA usage
                os.environ['CUDA_VISIBLE_DEVICES'] = ''
                
                print(f"[INFO] Retrying with CPU (forced)...")
                continue
            else:
                raise
    
    model.eval()
    print(f"[INFO] Model ready for testing\n")
    
    results = []
    
    # Test each prompt type
    for i, (prompt_type, prompt_fn) in enumerate(PROMPT_TEMPLATES.items(), 1):
        print("=" * 80)
        print(f"TEST {i}/{len(PROMPT_TEMPLATES)}: {prompt_type}")
        print("=" * 80)
        
        prompt = prompt_fn(code)
        
        print(f"\n[PROMPT]")
        print("-" * 80)
        print(prompt)
        print("-" * 80)
        
        # Generate
        enc = tokenizer(prompt.strip(), return_tensors="pt", truncation=True, max_length=512)
        input_ids = enc["input_ids"].to(device_to_use)
        prompt_len = input_ids.shape[1]
        
        with torch.no_grad():
            output_ids = model.generate(
                input_ids,
                max_new_tokens=max_tokens,
                do_sample=False,
                verbose=False
            )
        
        gen_tokens = output_ids[0][prompt_len:]
        output_text = tokenizer.decode(gen_tokens, skip_special_tokens=True).strip()
        
        if len(output_text) == 0:
            output_text = tokenizer.decode(output_ids[0], skip_special_tokens=True).strip()
        
        pred_label = extract_label(output_text)
        is_correct = (pred_label == expected_label)
        
        print(f"\n[GEMMA MODEL OUTPUT]")
        print("-" * 80)
        print(output_text if output_text else "(empty)")
        print("-" * 80)
        print(f"Extracted label: {pred_label.upper()}")
        print()
        
        results.append({
            "prompt_type": prompt_type,
            "prompt": prompt,
            "output": output_text,
            "predicted": pred_label,
            "correct": is_correct,
            "output_len": len(output_text)
        })
        
        # Clean up tensors after each test
        del enc
        del input_ids
        del output_ids
        
        # Periodic cleanup to prevent memory buildup
        if i % 3 == 0:
            gc.collect()
    
    # Cleanup
    del model
    clear_gpu_cache()
    
    # Simple summary - just show all outputs
    print("\n" + "=" * 80)
    print("ALL PROMPT OUTPUTS SUMMARY")
    print("=" * 80)
    
    print(f"\n[CODE TESTED]")
    print(f"Expected: {expected_label.upper()}")
    print(f"Device: {device_to_use}")
    print(f"Total Prompts: {len(results)}\n")
    
    print("=" * 80)
    print("COMPLETE MODEL OUTPUTS FOR EACH PROMPT")
    print("=" * 80)
    
    for i, r in enumerate(results, 1):
        print(f"\n[{i}] Prompt Type: {r['prompt_type']}")
        print("-" * 80)
        print("[Prompt Content]")
        print(r['prompt'][:300] + "..." if len(r['prompt']) > 300 else r['prompt'])
        print("-" * 80)
        print("[Gemma Model Output]")
        print(r['output'] if r['output'] else "(empty)")
        print("-" * 80)
        print(f"[Extracted Label] {r['predicted'].upper()}")
        print("=" * 80)
    
    # Save results to JSON file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    result_file = os.path.join(OUTPUT_DIR, f"prompt_outputs_{timestamp}.json")
    
    save_data = {
        "timestamp": timestamp,
        "code_snippet": code,
        "expected_label": expected_label,
        "device": device_to_use,
        "max_tokens": max_tokens,
        "total_prompts": len(results),
        "results": [
            {
                "prompt_type": r["prompt_type"],
                "prompt": r["prompt"],
                "model_output": r["output"],
                "extracted_label": r["predicted"]
            }
            for r in results
        ]
    }
    
    with open(result_file, "w", encoding="utf-8") as f:
        json.dump(save_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n[SAVED] All outputs saved to: {result_file}")
    
    return results

def test_prompt_length_comparison(code, max_tokens=64):
    """Compare short vs long prompts to test OOM and effectiveness."""
    
    print("\n" + "=" * 80)
    print("PROMPT LENGTH COMPARISON TEST")
    print("=" * 80)
    
    # Split prompts into verified vs new for comparison
    verified_prompts = ["judge_only", "multiple_choice_ab", "assess_security", "abc_choice"]
    new_prompts = [p for p in PROMPT_TEMPLATES.keys() if p not in verified_prompts]
    
    # Test verified prompts first
    short_prompts = verified_prompts
    long_prompts = new_prompts
    
    print(f"\n[CODE TO TEST]")
    print("-" * 80)
    print(code)
    print("-" * 80)
    
    # Test verified prompts first
    print(f"\n[TESTING VERIFIED PROMPTS] (judge_only, multiple_choice_ab, assess_security, abc_choice)")
    print("=" * 80)
    
    short_results = []
    for prompt_type in short_prompts:
        print(f"\nTesting: {prompt_type}")
        print("-" * 40)
        
        try:
            result = test_prompt(
                code, 
                prompt_type=prompt_type, 
                max_tokens=max_tokens, 
                show_prompt=False
            )
            if result:
                short_results.append({
                    "prompt_type": prompt_type,
                    "label": result["label"],
                    "output_length": len(result["output"]),
                    "success": True
                })
                print(f"✅ Success: {result['label']}")
            else:
                short_results.append({
                    "prompt_type": prompt_type,
                    "label": "unknown",
                    "output_length": 0,
                    "success": False
                })
                print("❌ Failed")
        except Exception as e:
            short_results.append({
                "prompt_type": prompt_type,
                "label": "error",
                "output_length": 0,
                "success": False
            })
            print(f"❌ Error: {e}")
    
    # Test new prompts
    print(f"\n[TESTING NEW EXPLICIT INSTRUCTION PROMPTS] (8 new prompts)")
    print("=" * 80)
    
    long_results = []
    for prompt_type in long_prompts:
        print(f"\nTesting: {prompt_type}")
        print("-" * 40)
        
        try:
            result = test_prompt(
                code, 
                prompt_type=prompt_type, 
                max_tokens=max_tokens, 
                show_prompt=False
            )
            if result:
                long_results.append({
                    "prompt_type": prompt_type,
                    "label": result["label"],
                    "output_length": len(result["output"]),
                    "success": True
                })
                print(f"✅ Success: {result['label']}")
            else:
                long_results.append({
                    "prompt_type": prompt_type,
                    "label": "unknown",
                    "output_length": 0,
                    "success": False
                })
                print("❌ Failed")
        except Exception as e:
            long_results.append({
                "prompt_type": prompt_type,
                "label": "error",
                "output_length": 0,
                "success": False
            })
            print(f"❌ Error: {e}")
    
    # Summary
    print(f"\n[COMPARISON SUMMARY]")
    print("=" * 80)
    
    short_success = sum(1 for r in short_results if r["success"])
    long_success = sum(1 for r in long_results if r["success"])
    
    print(f"Short prompts: {short_success}/{len(short_results)} successful")
    print(f"Long prompts: {long_success}/{len(long_results)} successful")
    
    if short_success > long_success:
        print("🎉 Short prompts perform better!")
    elif long_success > short_success:
        print("⚠️  Long prompts perform better (but may cause OOM)")
    else:
        print("🤔 Both perform similarly")
    
    return short_results, long_results

def test_primevul_samples(num_samples=5, max_tokens=64):
    """Test prompts on PrimeVul dataset samples."""
    import json
    
    print("\n" + "=" * 80)
    print("TESTING PROMPTS ON PRIMEVUL DATASET SAMPLES")
    print("=" * 80)
    
    # Load PrimeVul samples
    dataset_path = "/Users/chunz/Downloads/prime_dataset/primevul_vul400.jsonl"
    
    try:
        with open(dataset_path, 'r', encoding='utf-8') as f:
            samples = []
            for i, line in enumerate(f):
                if i >= num_samples:
                    break
                sample = json.loads(line.strip())
                samples.append(sample)
        
        print(f"[INFO] Loaded {len(samples)} samples from PrimeVul dataset")
        
        # Test each sample with all prompts
        for i, sample in enumerate(samples, 1):
            print(f"\n" + "=" * 80)
            print(f"SAMPLE {i}/{len(samples)}: {sample.get('cve', 'Unknown CVE')}")
            print("=" * 80)
            
            code = sample['func']
            cwe = sample.get('cwe', ['Unknown'])[0] if sample.get('cwe') else 'Unknown'
            cve_desc = sample.get('cve_desc', 'No description')
            
            print(f"[CWE] {cwe}")
            print(f"[CVE] {sample.get('cve', 'Unknown')}")
            print(f"[DESCRIPTION] {cve_desc[:100]}...")
            
            print(f"\n[CODE SAMPLE]")
            print("-" * 80)
            print(code[:500] + "..." if len(code) > 500 else code)
            print("-" * 80)
            
            # Test with all prompts
            results = compare_all_prompts(code, expected_label="vul", max_tokens=max_tokens)
            
            # Show summary
            correct_count = sum(1 for r in results if r['correct'])
            total_count = len(results)
            
            print(f"\n[SUMMARY] {correct_count}/{total_count} prompts predicted correctly")
            
            if correct_count == 0:
                print("❌ No prompts predicted correctly for this sample")
            elif correct_count == total_count:
                print("✅ All prompts predicted correctly!")
            else:
                print(f"⚠️  Partial success: {correct_count}/{total_count}")
            
            # Show which prompts worked
            working_prompts = [r['prompt_type'] for r in results if r['correct']]
            if working_prompts:
                print(f"[WORKING PROMPTS] {', '.join(working_prompts)}")
            
            print("\n" + "=" * 80)
            
    except FileNotFoundError:
        print(f"[ERROR] Dataset file not found: {dataset_path}")
        print("[INFO] Please ensure the PrimeVul dataset is available")
    except Exception as e:
        print(f"[ERROR] Failed to load dataset: {e}")

def main():
    parser = argparse.ArgumentParser(
        description="Test vulnerability detection prompts",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # List all predefined samples
  python testprompt.py --list-samples
  
  # Test with default vulnerable sample (all prompts)
  python testprompt.py
  
  # Test specific PrimeVul sample
  python testprompt.py --sample sample_1_cve2022_31307
  python testprompt.py --sample sample_2_cve2022_30592
  python testprompt.py --sample sample_3_cve2022_25139
  
  # Test with custom code
  python testprompt.py --code "void foo(char* buf) { gets(buf); }"
  
  # Test single prompt only
  python testprompt.py --no-compare --prompt cwe_focused
  
  # Test on PrimeVul dataset samples
  python testprompt.py --test-primevul --primevul-samples 10
  
  # Test short vs long prompts (OOM comparison)
  python testprompt.py --test-length-comparison
  
Available prompts (16 types - 基于实际测试结果优化):
  
  ✅ 已验证成功案例 (基于 promptresult.out 实际测试):
  judge_only - "Judge this code" + "Judgment:" [✅ 成功: "The code is vulnerable."]
  multiple_choice_ab - "Choose one: A) vulnerable B) not-vulnerable" [✅ 成功: "A"]
  assess_security - "Assess the security" + "Assessment:" [✅ 成功: "vulnerable to buffer overflow"]
  abc_choice - "Choose: A) Vulnerable B) Safe C) Unknown" [✅ 成功: "A" + 解释]
  
  🆕 新增明确指令prompt (针对gemma-2b优化):
  force_answer - "You must answer with only one word: vulnerable or safe"
  explicit_instruction - "INSTRUCTION: Determine if this code has security vulnerabilities"
  binary_decision - "Is this code vulnerable? Answer YES or NO only"
  security_status - "What is the security status of this code?"
  vulnerability_check - "Check for vulnerabilities in this code"
  risk_level - "Rate the security risk: HIGH, MEDIUM, or LOW"
  security_classify - "Classify this code as SECURE or VULNERABLE"
  direct_question - "Does this code contain security vulnerabilities?"
  
  🛡️ 防自相矛盾prompt (解决重复和混乱问题):
  no_repeat - "Answer only: VULNERABLE or SAFE. Do not repeat."
  stop_instruction - "Is this code vulnerable? Answer and stop."
  single_line - "Vulnerable or Safe?"
  strict_format - "Format: [VULNERABLE] or [SAFE]"
  
  核心策略 (基于实际测试结果):
  - ✅ 指令性动词 + 明确输出格式 + 简短代码片段
  - ✅ 强制选择格式避免代码补全
  - ✅ 针对gemma-2b模型的明确指令设计
  - 🛡️ 防重复和自相矛盾的特殊格式
        """
    )
    
    parser.add_argument(
        "--code",
        type=str,
        default=None,
        help="C/C++ code to test (or use --sample)"
    )
    
    parser.add_argument(
        "--sample",
        type=str,
        default=None,
        help="Use predefined test sample (e.g., 'gets', 'malloc', 'safe_add')"
    )
    
    parser.add_argument(
        "--list-samples",
        action="store_true",
        help="List all available predefined samples"
    )
    
    parser.add_argument(
        "--compare",
        action="store_true",
        default=True,
        help="Test all prompt types and compare results (default: True for sbatch)"
    )
    
    parser.add_argument(
        "--no-compare",
        action="store_true",
        help="Disable compare mode, test single prompt only"
    )
    
    parser.add_argument(
        "--prompt",
        type=str,
        default="judge_only",
        choices=list(PROMPT_TEMPLATES.keys()),
        help="Prompt template to use (default: judge_only - 基于实际测试验证的成功案例)"
    )
    
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=32,
        help="Maximum tokens to generate (default: 32)"
    )
    
    parser.add_argument(
        "--no-show-prompt",
        action="store_true",
        help="Don't show the prompt content"
    )
    
    parser.add_argument(
        "--device",
        type=str,
        default=None,
        choices=["cpu", "cuda", "cuda:0", "cuda:1"],
        help="Device to use (default: auto-detect)"
    )
    
    parser.add_argument(
        "--test-primevul",
        action="store_true",
        help="Test prompts on PrimeVul dataset samples"
    )
    
    parser.add_argument(
        "--primevul-samples",
        type=int,
        default=5,
        help="Number of PrimeVul samples to test (default: 5)"
    )
    
    parser.add_argument(
        "--test-length-comparison",
        action="store_true",
        help="Test short vs long prompts to compare OOM and effectiveness"
    )
    
    args = parser.parse_args()
    
    # Override device if specified (must declare global first)
    global DEVICE
    
    # Check GPU memory status
    if torch.cuda.is_available() and not args.device:
        print("\n" + "="*80)
        print("GPU MEMORY STATUS")
        print("="*80)
        has_enough_memory = check_gpu_memory()
        if not has_enough_memory:
            print("[INFO] Recommendation: Use --device cpu to force CPU mode")
            print("[INFO] Auto-switching to CPU due to low GPU memory...")
            DEVICE = "cpu"
        print("="*80 + "\n")
    
    if args.device:
        DEVICE = args.device
        print(f"[INFO] Using device: {DEVICE}")
    
    # List samples
    if args.list_samples:
        print("\n" + "="*80)
        print("AVAILABLE PREDEFINED SAMPLES")
        print("="*80)
        print()
        print(f"{'Sample Name':<20} {'Type':<10} {'Description':<45}")
        print("-"*80)
        for name, sample in TEST_SAMPLES.items():
            status = "🔴 VUL" if sample["expected"] == "vul" else "🟢 SAFE"
            print(f"{name:<20} {status:<10} {sample['description']:<45}")
        print()
        print("Usage: python testprompt.py --sample <name> [--compare]")
        return
    
    # Get code to test
    code = None
    expected_label = None
    sample_name = None
    
    if args.sample:
        if args.sample not in TEST_SAMPLES:
            print(f"Error: Sample '{args.sample}' not found.")
            print(f"Use --list-samples to see available samples.")
            return
        
        sample = TEST_SAMPLES[args.sample]
        code = sample["code"]
        expected_label = sample["expected"]
        sample_name = args.sample
        
        print(f"\n[INFO] Using predefined sample: {args.sample}")
        print(f"[INFO] Description: {sample['description']}")
        print(f"[INFO] Expected label: {expected_label.upper()}")
    elif args.code:
        code = args.code
        print(f"\n[INFO] Using custom code")
    else:
        # Use default sample (first sample from PrimeVul dataset)
        sample = TEST_SAMPLES["sample_1_cve2022_31307"]
        code = sample["code"]
        expected_label = sample["expected"]
        sample_name = "sample_1_cve2022_31307"
        print(f"\n[INFO] No code or sample specified, using default vulnerable example")
        print(f"[INFO] Description: {sample['description']}")
        print(f"[INFO] Expected label: {expected_label.upper()}")
    
    # Test PrimeVul dataset if requested
    if args.test_primevul:
        print(f"\n[INFO] Testing {args.primevul_samples} PrimeVul samples with all prompts")
        test_primevul_samples(num_samples=args.primevul_samples, max_tokens=args.max_tokens)
        return
    
    # Test prompt length comparison if requested
    if args.test_length_comparison:
        # Use default vulnerable sample for comparison
        sample = TEST_SAMPLES["sample_1_cve2022_31307"]
        code = sample["code"]
        print(f"\n[INFO] Testing prompt length comparison")
        test_prompt_length_comparison(code, max_tokens=args.max_tokens)
        return
    
    # Disable compare if --no-compare is specified
    if args.no_compare:
        args.compare = False
    
    # Compare all prompts (default for sbatch)
    if args.compare:
        if expected_label is None:
            print("[WARNING] No expected label for custom code, assuming 'vul'")
            expected_label = "vul"
        
        print(f"\n[INFO] Running in COMPARE mode - testing all {len(PROMPT_TEMPLATES)} prompts")
        print(f"[INFO] 4 verified + 8 explicit instruction + 4 anti-contradiction prompts\n")
        
        compare_all_prompts(code, expected_label=expected_label, max_tokens=args.max_tokens)
        return
    
    # Single prompt test
    print(f"\n[TEST CODE]")
    print("-" * 80)
    print(code)
    print("-" * 80)
    
    result = test_prompt(
        code,
        prompt_type=args.prompt,
        max_tokens=args.max_tokens,
        show_prompt=not args.no_show_prompt
    )
    
    if result:
        print("\n" + "="*80)
        print("TEST SUMMARY")
        print("="*80)
        print(f"\nPrompt Type: {args.prompt}")
        print(f"Predicted: {result['label'].upper()}")
        print(f"Output Length: {len(result['output'])} characters")
        
        if expected_label:
            is_correct = (result['label'] == expected_label)
            print(f"Expected: {expected_label.upper()}")
            
            if is_correct:
                print(f"\n✅ CORRECT - Model identified it as {expected_label}!")
            elif result['label'] == 'unknown':
                print(f"\n⚠️  UNKNOWN - Try: --max-tokens 64 or use --compare to test all prompts")
            else:
                print(f"\n❌ WRONG - Expected {expected_label}, got {result['label']}")
                print(f"   Try: python testprompt.py --sample {sample_name or 'default'} --compare")


if __name__ == "__main__":
    main()
