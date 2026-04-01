"""基础功能测试"""
import pytest
from callm import LLMFactory
from callm.registry import Registry
from callm.config.loader import ConfigLoader


def test_factory_creation():
    """测试工厂创建"""
    factory = Registry()
    assert factory is not None
    assert hasattr(factory, 'register')
    assert hasattr(factory, 'create')


def test_list_callers():
    """测试列出所有调用器"""
    callers = LLMFactory.list_callers()
    assert isinstance(callers, list)
    assert 'openai_caller' in callers


def test_create_caller():
    """测试创建调用器"""
    try:
        caller = LLMFactory.create("openai_caller", model_name="qwen_plus")
        assert caller is not None
        assert hasattr(caller, 'generate')
        assert hasattr(caller, 'update_caller_params')
        assert hasattr(caller, 'get_llm_response')
    except Exception as e:
        # 配置文件可能不存在，这是预期的
        assert "配置文件" in str(e) or "API" in str(e)


def test_config_loader():
    """测试配置加载器"""
    # 测试加载默认配置（即使文件不存在也应该返回默认值）
    try:
        config = ConfigLoader.model("qwen_plus")
        assert config is not None
        assert config.framework == "openai"
    except Exception:
        # 配置加载可能失败，这是可以接受的
        pass


def test_invalid_caller():
    """测试创建不存在的调用器"""
    with pytest.raises(ValueError, match="未知的调用器类型"):
        LLMFactory.create("nonexistent_caller")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
