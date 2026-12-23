import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

/** 安全渲染 Markdown(react-markdown 不使用 innerHTML),支持 GFM 表格/删除线等。 */
export default function MarkdownView({ text }: { text: string }) {
  return (
    <div className="markdown">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          a: (props) => (
            <a {...props} target="_blank" rel="noopener noreferrer" />
          ),
          code: (props) => {
            const { className, children, ...rest } = props;
            // 块级代码块带有 language- 类名,行内 code 则没有
            const isBlock = /language-/.test(className || "");
            if (isBlock) {
              return (
                <code className={className} {...rest}>
                  {children}
                </code>
              );
            }
            return (
              <code className="inline-code" {...rest}>
                {children}
              </code>
            );
          },
          pre: (props) => (
            <div className="code-block">
              <pre {...props} />
            </div>
          ),
        }}
      >
        {text}
      </ReactMarkdown>
    </div>
  );
}
