from openai.types.chat import ChatCompletion
from pytest import mock

from main import main


@mock(openai)
def test_single_llm_call():

    assert 
