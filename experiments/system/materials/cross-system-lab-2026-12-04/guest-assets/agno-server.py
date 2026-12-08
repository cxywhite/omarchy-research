import json
import pathlib
import sys
sys.path.insert(0, "/opt/cross-system-assets/agno-py314")
from agno.db.sqlite import SqliteDb
from agno.os import AgentOS
from agno.workflow import Step, StepInput, StepOutput, Workflow
import uvicorn
from workload import execute

def bounded_task(step_input: StepInput) -> StepOutput:
    request = step_input.input
    if isinstance(request, str):
        request = json.loads(request)
    if not isinstance(request, dict):
        raise ValueError('Expected one bounded workload object')
    return StepOutput(content=json.dumps(execute(request)))

db = SqliteDb(id="comparison-db", db_file=str(pathlib.Path.cwd() / "runs.db"))
workflow = Workflow(id="bounded-system-task", name="Bounded system task", db=db, steps=[Step(name="Execute workload", executor=bounded_task)], telemetry=False)
agent_os = AgentOS(id="comparison-agent-os", db=db, workflows=[workflow], telemetry=False, tracing=False)
app = agent_os.get_app()
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=7777, log_level="info")
