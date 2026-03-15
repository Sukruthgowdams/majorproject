"""
Additional route for LangChain Agent.
Add this to routes.py before the health_check endpoint.
"""

@router.post("/agent", response_model=dict)
async def langchain_agent(
    request: dict,
    token: str = Depends(verify_token)
):
    """
    Use LangChain agent for intelligent task routing.
    The agent will automatically choose the right tool based on the request.
    
    Args:
        request: Dictionary with 'task' or 'question' field
        
    Returns:
        Agent response
    """
    try:
        from backend.langchain.tools import get_agent_executor
        
        task = request.get("task") or request.get("question") or request.get("input")
        
        if not task:
            raise HTTPException(status_code=400, detail="No task, question, or input provided")
        
        agent = get_agent_executor()
        result = agent.invoke({"input": task})
        
        return {
            "success": True,
            "task": task,
            "result": result.get("output", ""),
            "intermediate_steps": len(result.get("intermediate_steps", []))
        }
    
    except Exception as e:
        print(f"ERROR in agent endpoint: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
