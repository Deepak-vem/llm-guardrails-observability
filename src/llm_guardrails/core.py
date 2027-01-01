"""Guardrails and observability primitives."""
from __future__ import annotations
import re, time
from dataclasses import dataclass, field
EMAIL=re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE=re.compile(r"\b\d{3}[- ]\d{3}[- ]\d{4}\b")
INJECTION=("ignore previous instructions","system prompt","developer message","bypass safety")
def redact_pii(text:str)->str:
    return PHONE.sub("[PHONE]",EMAIL.sub("[EMAIL]",text))
def detect_prompt_injection(text:str)->list[str]:
    low=text.lower(); return [p for p in INJECTION if p in low]
@dataclass
class Trace:
    model:str; input_tokens:int; output_tokens:int; latency_ms:float; blocked:bool=False
    def estimated_cost(self,input_rate:float,output_rate:float)->float:
        return round(self.input_tokens/1000*input_rate+self.output_tokens/1000*output_rate,6)
@dataclass
class Metrics:
    traces:list[Trace]=field(default_factory=list)
    def add(self,trace:Trace): self.traces.append(trace)
    def summary(self)->dict:
        if not self.traces: return {"requests":0,"blocked":0,"avg_latency_ms":0}
        return {"requests":len(self.traces),"blocked":sum(t.blocked for t in self.traces),"avg_latency_ms":round(sum(t.latency_ms for t in self.traces)/len(self.traces),2)}
def guard(text:str)->dict:
    findings=detect_prompt_injection(text)
    return {"allowed":not findings,"findings":findings,"safe_text":redact_pii(text)}
