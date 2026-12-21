"""真的用 stdio 啟動伺服器，確認 MCP 用戶端看得到工具與 prompts。"""
import sys

from conftest import ROOT, run


def test_server_starts_and_lists_tools():
    from mcp import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    async def go():
        params = StdioServerParameters(command=sys.executable, args=[str(ROOT / "pikpak_mcp.py")], env={})
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                tools = {t.name: t for t in (await s.list_tools()).tools}
                prompts = [p.name for p in (await s.list_prompts()).prompts]
                res = await s.call_tool("pikpak_list", {"path": "/"})
                return tools, prompts, res

    tools, prompts, res = run(go())
    assert len(tools) >= 25
    assert tools["pikpak_trash"].annotations.destructive_hint is True
    assert tools["pikpak_list"].annotations.read_only_hint is True
    assert "plan_id" in tools["pikpak_organize"].input_schema["properties"]
    assert set(prompts) == {"organize_folder", "free_up_space"}
    # 沒設帳密時，錯誤訊息要講清楚
    assert res.is_error and "PIKPAK_USERNAME" in res.content[0].text
