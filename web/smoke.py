"""Exercise the built workbench using real HTTP, isolated SQLite projects and Chromium.

Run from web/ after npm run build. Install Playwright for Python and its Chromium
browser first. Set SDD_PYTHON if the app uses a different Python environment.
"""

from contextlib import contextmanager
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright


@contextmanager
def server(root, mode, secret):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    script = """
from pathlib import Path
import os, sys, uvicorn
from sdd_workbench.api import make_app
from sdd_workbench.store import Store
root = Path(sys.argv[1])
mode = sys.argv[2]
store = Store(root / 'project.db', str(root), mode, os.environ['SDD_OWNER_TOKEN'])
uvicorn.run(make_app(store, root), host='127.0.0.1', port=int(sys.argv[3]), log_level='warning')
"""
    process = subprocess.Popen(
        [os.environ.get("SDD_PYTHON", sys.executable), "-c", script, str(root), mode, str(port)],
        env={**os.environ, "SDD_OWNER_TOKEN": secret, "USERPROFILE": str(root / "home"), "HOME": str(root / "home")},
    )
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(100):
            if process.poll() is not None:
                raise RuntimeError("App exited during startup")
            try:
                with urlopen(base + "/api/config", timeout=1):
                    break
            except OSError:
                time.sleep(0.1)
        yield base
    finally:
        process.terminate()
        process.wait(timeout=10)


def button(page, name):
    page.get_by_role("button", name=name, exact=True).click()


def layout(page):
    heading = page.locator("main header h1")
    assert page.locator("h1").count() == 1
    assert heading.inner_text() == page.locator("nav [aria-current=page]").inner_text()
    for width in (1440, 1024, 768, 402, 390, 320):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        if width <= 480:
            positions = page.locator("nav button").evaluate_all(
                "(buttons) => buttons.map(button => button.offsetTop)"
            )
            assert len(set(positions)) == 1, width
    page.set_viewport_size({"width": 1280, "height": 900})


def workflow_guide(page, local_mode):
    button(page, "流程指南")
    dialog = page.get_by_role("dialog")
    steps = dialog.locator(".step")
    assert steps.count() == 14
    layout(page)
    for mode, expected in (("轻量", 4), ("标准", 7), ("完整", 14)):
        button(dialog, mode)
        assert steps.count() == expected
    button(dialog, "复盘")
    dialog.get_by_text("交付记录、缺陷及验收反馈", exact=True).wait_for()
    assert dialog.get_by_role("button", name="使用说明").bounding_box()["y"] > 0
    button(dialog, "使用说明")
    dialog.get_by_text("接入本地项目" if local_mode else "接入团队项目", exact=True).wait_for()
    layout(page)
    button(dialog, "项目流程图")
    button(dialog, "需求及评审")
    if local_mode:
        button(dialog, "在安装目录查看 my-requirements-specification")
        assert page.get_by_label("查找 Skill").input_value() == "my-requirements-specification"
    else:
        button(dialog, "在下载目录查看 my-requirements-specification")
        assert page.get_by_label("筛选可下载的 Skill").input_value() == "my-requirements-specification"
        page.get_by_label("目标客户端").select_option("qoder")
        page.get_by_text(".qoder/skills/my-requirements-specification/SKILL.md", exact=True).wait_for()
        with page.expect_download() as event:
            button(page, "下载 my-requirements-specification")
        package = event.value
        assert package.suggested_filename == "my-requirements-specification.zip"
        with ZipFile(package.path()) as archive:
            assert "my-requirements-specification/SKILL.md" in archive.namelist()
        page.get_by_role("status").get_by_text("my-requirements-specification.zip", exact=True).wait_for()
        page.get_by_label("目标客户端").select_option("claude")
        page.get_by_text(".claude/skills/my-requirements-specification/SKILL.md", exact=True).wait_for()
        layout(page)


def about(page):
    with page.expect_popup() as event:
        page.get_by_role("link", name="项目首页", exact=True).click()
    doc = event.value
    doc.locator("#intro-title").wait_for()
    assert doc.locator("h1").count() == 1
    for width in (1440, 1024, 768, 390, 320):
        doc.set_viewport_size({"width": width, "height": 900})
        assert doc.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
    doc.get_by_role("link", name="查看交付示例", exact=True).click()
    doc.get_by_role("heading", name="在工作台查看验证码登录的 Skill 产物", exact=True).wait_for()
    assert doc.evaluate("Boolean(document.querySelector(':target'))")
    doc.go_back()
    doc.get_by_role("link", name="本地快速开始", exact=True).click()
    assert doc.locator(":target").inner_text() == "快速开始"
    doc.get_by_role("heading", name="macOS / Linux", exact=True).wait_for()
    doc.get_by_role("heading", name="Windows（PowerShell）", exact=True).wait_for()
    doc.get_by_role("link", name="领域本体如何贯穿交付", exact=True).click()
    assert doc.locator("table").first.locator("tbody tr").count() == 9
    assert doc.locator("table").nth(1).locator("tbody tr").count() == 10
    doc.get_by_role("link", name="完整方法与反例").click()
    doc.get_by_role("heading", name="从行为到证据").wait_for()
    doc.go_back()
    doc.set_viewport_size({"width": 320, "height": 900})
    assert doc.evaluate("document.documentElement.scrollWidth <= innerWidth")
    doc.close()


def local(page, root):
    page.get_by_text("my-project-init", exact=True).wait_for()
    about(page)
    names = page.locator(".skill strong").all_text_contents()
    assert len(names) == 10 and names[:3] == [
        "my-project-init", "my-requirements-specification", "my-review-artifact"
    ]
    button(page, "添加入门 Skill")
    starter = page.locator(".skill:has(:checked)")
    assert starter.locator("strong").all_text_contents() == names[:3]
    for _ in names[:3]:
        starter.first.locator("input").uncheck()
    workflow_guide(page, True)
    assert page.locator(".skill strong").all_text_contents() == ["my-requirements-specification"]
    page.get_by_label("查找 Skill").fill("")
    page.get_by_text("my-requirements-specification", exact=True).first.click()
    layout(page)
    page.get_by_label("GitHub Copilot").check()
    page.get_by_label("腾讯 WorkBuddy").check()
    page.get_by_label("阿里 Qoder").check()
    button(page, "预览变更")
    page.get_by_role("button", name="应用方案").wait_for()
    page.get_by_label("GitHub Copilot").uncheck()
    assert not page.get_by_role("button", name="应用方案").count()
    button(page, "预览变更")
    page.get_by_label("搜索文件路径").fill("no-matching-path")
    page.get_by_text("没有匹配的文件路径。", exact=True).wait_for()
    button(page, "应用方案")
    page.get_by_text("已应用变更", exact=True).wait_for()
    assert (root / ".agents/skills/my-requirements-specification/SKILL.md").exists()
    assert (root / ".workbuddy/skills/my-requirements-specification/references/ontology.md").is_file()
    assert (root / ".qoder/skills/my-requirements-specification/SKILL.md").is_file()
    button(page, "检查本次安装")
    page.get_by_text("安装记录正常").wait_for()
    layout(page)
    button(page, "产物版本")
    layout(page)
    button(page, "登记产物")
    page.get_by_label("稳定 ID").fill("RS-login")
    page.get_by_label("标题", exact=True).fill("验证码")
    page.get_by_label("正文（Markdown）").fill("只能成功一次")
    button(page, "保存 v1 草稿")
    reference = page.locator(".reference").inner_text()
    page.get_by_label("评审依据或退回原因").fill("已核对并发场景")
    button(page, "确认此版本")
    page.get_by_text("已确认", exact=True).wait_for()
    button(page, "关闭")
    button(page, "工作项")
    button(page, "新建工作项")
    page.get_by_label("标题", exact=True).fill("并发测试")
    page.get_by_label("已有材料").select_option("prd")
    expect(page.locator(".stage-guide h4")).to_contain_text("适用设计")
    page.get_by_label("此任务涉及高风险变更").check()
    expect(page.locator(".stage-guide h4")).to_contain_text("技术及数据设计评审")
    page.get_by_label("待补输入（选填）").fill("待补已确认原型")
    button(page, "创建工作项")
    page.get_by_text("并发测试", exact=True).click()
    page.get_by_text("核对输入材料，领取并开始处理。", exact=True).wait_for()
    assert page.get_by_label("待补输入", exact=True).input_value() == "待补已确认原型"
    button(page, "开始处理")
    page.get_by_text("完成交付后，填写产物版本和验证结果，再提交评审。", exact=True).wait_for()
    page.get_by_label("待补输入", exact=True).fill("待补目标库测试数据")
    button(page, "保存待补输入")
    expect(page.get_by_role("button", name="保存待补输入", exact=True)).to_be_disabled()
    page.get_by_label("交接证据").fill("暂存的交接证据")
    button(page, "查看 my-prd-to-dev-spec 的详情")
    expect(page.get_by_label("适用阶段")).to_have_value("技术及数据设计评审")
    button(page, "返回工作项")
    assert page.get_by_label("交接证据").input_value() == "暂存的交接证据"
    assert page.get_by_label("待补输入", exact=True).input_value() == "待补目标库测试数据"
    button(page, "关闭")
    button(page, "Skill 下载")
    page.get_by_label("筛选可下载的 Skill").fill("测试计划用例及评审")
    page.get_by_role("button", name="查看 my-test-acceptance 的详情", exact=True).wait_for()
    button(page, "工作项")
    page.get_by_text("并发测试", exact=True).click()
    assert page.get_by_label("待补输入", exact=True).input_value() == "待补目标库测试数据"
    page.get_by_label("交接证据").fill(reference)
    button(page, "提交评审")
    page.get_by_label("评审意见").fill("暂存的评审意见")
    button(page, "查看 my-prd-to-dev-spec 的详情")
    expect(page.get_by_label("适用阶段")).to_have_value("技术及数据设计评审")
    button(page, "返回工作项")
    assert page.get_by_label("评审意见").input_value() == "暂存的评审意见"
    button(page, "评审通过")
    page.locator("dialog").get_by_text("已完成", exact=True).wait_for()
    button(page, "关闭")
    button(page, "产物版本")
    page.get_by_text("RS-login", exact=True).click()
    page.get_by_label("验收工作项").select_option(index=1)
    page.get_by_label("业务接收依据").fill("对应工作项已完成")
    button(page, "归档并设为有效版本")
    page.get_by_text("已归档", exact=True).wait_for()
    with page.expect_download() as event:
        button(page, "下载交付包")
    assert event.value.failure() is None


def login(page, secret):
    page.get_by_label("个人访问令牌").fill(secret)
    button(page, "登录项目")
    page.get_by_role("heading", name="工作项", exact=True).wait_for()
    assert page.evaluate("!localStorage.length && !sessionStorage.length")


def team(page, secret):
    page.get_by_label("个人访问令牌").wait_for()
    about(page)
    login(page, secret)
    about(page)
    workflow_guide(page, False)
    layout(page)
    assert not page.get_by_role("button", name="项目配置").count()
    button(page, "项目成员")
    layout(page)
    button(page, "添加成员")
    page.get_by_label("成员名称").fill("dev")
    button(page, "创建访问令牌")
    token = page.get_by_label("新成员访问令牌").input_value()
    button(page, "完成交接")
    button(page, "工作项")
    button(page, "新建工作项")
    page.get_by_label("标题", exact=True).fill("团队交接")
    page.get_by_role("combobox", name="负责人").select_option("dev")
    button(page, "创建工作项")
    page.get_by_text("团队交接", exact=True).wait_for()
    button(page, "退出登录")
    login(page, token)
    button(page, "产物版本")
    button(page, "登记产物")
    page.get_by_label("稳定 ID").fill("RS-team")
    page.get_by_label("标题", exact=True).fill("团队需求")
    page.get_by_label("正文（Markdown）").fill("同一验证码只能成功消费一次")
    button(page, "保存 v1 草稿")
    reference = page.locator(".reference").inner_text()
    button(page, "关闭")
    button(page, "工作项")
    page.get_by_text("团队交接", exact=True).click()
    button(page, "开始处理")
    page.get_by_label("交接证据").fill(reference)
    button(page, "提交评审")
    page.locator("dialog").get_by_text("待评审", exact=True).wait_for()
    assert not page.get_by_role("button", name="评审通过").count()
    button(page, "关闭")
    button(page, "退出登录")
    login(page, secret)
    button(page, "产物版本")
    page.get_by_text("RS-team", exact=True).click()
    assert page.locator(".reference").inner_text() == reference
    button(page, "关闭")
    button(page, "工作项")
    page.get_by_text("团队交接", exact=True).click()
    page.locator("dialog .evidence").get_by_text(reference, exact=True).wait_for()
    button(page, "查看交付文档 · RS-team v1")
    assert page.locator("dialog .reference").inner_text() == reference
    page.locator("dialog article").get_by_text("同一验证码只能成功消费一次").wait_for()
    button(page, "关闭")
    button(page, "工作项")
    page.get_by_text("团队交接", exact=True).click()
    button(page, "评审通过")
    page.locator("dialog").get_by_text("已完成", exact=True).wait_for()
    button(page, "关闭")
    button(page, "项目成员")
    button(page, "撤销访问")
    button(page, "确认撤销")
    page.get_by_text("dev", exact=True).wait_for(state="hidden")

    # Seed a restricted version, then administer grants through the same browser UI.
    headers = {"Authorization": "Bearer " + secret}
    api_root = page.url.rstrip("/") + "/api/"
    response = page.request.post(api_root + "members", headers=headers, data={"name": "guest", "role": "reviewer"})
    assert response.ok
    guest = response.json()["token"]
    response = page.request.post(api_root + "artifacts", headers=headers, data={
        "key": "RS-private", "title": "完整内部方案", "content": "完整保密正文", "revision": 0,
        "restricted": True, "scope": ["A", "B"], "sections": {"A": "可见条款", "B": "内部条款"},
    })
    assert response.ok
    button(page, "产物版本")
    page.get_by_text("RS-private", exact=True).click()
    page.locator("summary").filter(has_text="管理版本授权").click()
    panel = page.locator(".grant-panel")
    for action in ("read", "review", "export"):
        panel.get_by_label("授权操作").select_option(action)
        panel.get_by_label("授予成员").select_option("guest")
        if action == "export":
            panel.get_by_label("整份文档（含完整正文）").check()
        else:
            panel.get_by_label("A", exact=True).check()
        panel.get_by_label("到期时间（本地时间）").fill("2099-01-01T00:00")
        button(panel, "发放授权")
        panel.get_by_text("guest · " + {"read":"读取","review":"评审","export":"导出"}[action], exact=True).wait_for()
    export_record = panel.locator("li").filter(has_text="guest · 导出")
    button(export_record, "撤销授权")
    button(export_record, "确认撤销授权")
    export_record.get_by_text("整份文档 · 已撤销", exact=True).wait_for()
    button(page, "关闭")
    button(page, "退出登录")
    login(page, guest)
    button(page, "产物版本")
    page.get_by_text("RS-private", exact=True).click()
    page.locator("dialog article").get_by_text("可见条款", exact=False).wait_for()
    assert not page.get_by_role("button", name="下载交付包").count()
    assert "完整保密正文" not in page.locator("body").inner_text()
    assert "内部条款" not in page.locator("body").inner_text()
    page.locator("summary").filter(has_text="我的版本授权").click()
    assert not page.get_by_role("button", name="撤销授权").count()
    scope = page.get_by_role("group", name="本次评审条款")
    assert not scope.get_by_label("B", exact=True).count()
    scope.get_by_label("A", exact=True).check()
    page.get_by_label("评审依据或退回原因").fill("逐条核对 A")
    button(page, "确认所选条款")
    page.get_by_text("已记录确认 · A", exact=True).wait_for()
    version = page.request.get(api_root + "artifacts/RS-private/1", headers=headers).json()
    assert version["status"] == "draft" and version["reviews"][-1]["scope"] == ["A"]


if __name__ == "__main__":
    with sync_playwright() as automation:
        browser = automation.chromium.launch()
        print("Chromium", browser.version)
        for mode in ("local", "team"):
            with tempfile.TemporaryDirectory() as directory:
                secret = secrets.token_urlsafe(32)
                root = Path(directory)
                (root / "home").mkdir()
                with server(root, mode, secret) as url:
                    page = browser.new_page()
                    page.set_default_timeout(5000)
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(url)
                    if mode == "local":
                        local(page, root)
                    else:
                        team(page, secret)
                    assert not errors, errors
                    page.close()
                    print(mode, "passed")
        browser.close()
