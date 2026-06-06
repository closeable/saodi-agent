"""
RAG 总结服务：用户提问后，从向量库检索参考资料，
将提问和参考资料提交给大模型，让模型生成总结回复。
"""
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from rag.vector_store import VectorStoreService
from utils.prompt_loader import load_rag_prompts
from langchain_core.prompts import PromptTemplate
from model.factory import chat_model


def print_prompt(prompt):
    """调试用：打印最终渲染后的提示词文本"""
    print("="*20)
    print(prompt.to_string())
    print("="*20)
    return prompt


class RagSummarizeService(object):
    """基于检索增强生成（RAG）的问答总结服务"""

    def __init__(self):
        self.vector_store = VectorStoreService()
        self.vector_store.load_document()
        self.retriever = self.vector_store.get_retriever()
        self.prompt_text = load_rag_prompts()
        self.prompt_template = PromptTemplate.from_template(self.prompt_text)
        self.model = chat_model
        self.chain = self._init_chain()

    def _init_chain(self):
        """构建 LCEL 调用链：提示词 -> 调试打印 -> 模型 -> 字符串解析"""
        chain = self.prompt_template | print_prompt | self.model | StrOutputParser()
        return chain

    def retriever_docs(self, query: str) -> list[Document]:
        """根据查询从向量库检索相关文档"""
        return self.retriever.invoke(query)

    def rag_summarize(self, query: str) -> str:
        """执行 RAG 总结：检索文档 + 调用模型生成回复"""
        context_docs = self.retriever_docs(query)

        # 将检索到的文档拼接为上下文字符串
        context = ""
        counter = 0
        for doc in context_docs:
            counter += 1
            context += f"【参考资料{counter}】: 参考资料：{doc.page_content} | 参考元数据：{doc.metadata}\n"

        return self.chain.invoke(
            {
                "input": query,
                "context": context,
            }
        )


if __name__ == '__main__':
    rag = RagSummarizeService()

    print(rag.rag_summarize("小户型适合哪些扫地机器人"))
