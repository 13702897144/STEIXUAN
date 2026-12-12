//
//  ViewController.swift
//  WatchForge
//
//  STEIXUAN — Watch Hub iOS 客户端。
//  形态：WKWebView 直接加载指定页面，无地址栏 / 刷新按钮 / URL 展示。
//  底部免责声明为原生 UILabel，不向网页 DOM 注入任何内容。
//

import UIKit
import WebKit

final class ViewController: UIViewController, WKNavigationDelegate, WKUIDelegate {

    // MARK: - 配置
    private static let targetURL = URL(string: "https://steixuanhk.com/pages/watch-hub")!
    private static let appTitle = "WatchForge"

    // MARK: - 视图
    private var webView: WKWebView!
    private let disclaimerBar = UILabel()
    private var topConstraint: NSLayoutConstraint?
    private var bottomConstraint: NSLayoutConstraint?

    // MARK: - 生命周期
    override func viewDidLoad() {
        super.viewDidLoad()
        title = Self.appTitle
        view.backgroundColor = .white
        setupWebView()
        setupDisclaimerBar()

        // 启动即加载目标页，不显示任何加载提示
        webView.load(URLRequest(url: Self.targetURL))
    }

    override var preferredStatusBarStyle: UIStatusBarStyle { .lightContent }

    // MARK: - WebView
    private func setupWebView() {
        let config = WKWebViewConfiguration()
        config.preferences.javaScriptCanOpenWindowsAutomatically = true
        config.allowsInlineMediaPlayback = true
        config.websiteDataStore = .default()

        webView = WKWebView(frame: .zero, configuration: config)
        webView.translatesAutoresizingMaskIntoConstraints = false
        webView.navigationDelegate = self
        webView.uiDelegate = self
        webView.allowsBackForwardNavigationGestures = true
        webView.scrollView.bounces = true
        webView.backgroundColor = .white
        webView.isOpaque = true
        // 隐藏滚动条，避免出现浏览器式控件
        webView.scrollView.showsHorizontalScrollIndicator = false

        view.addSubview(webView)
        NSLayoutConstraint.activate([
            webView.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            webView.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            webView.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor)
        ])
    }

    // MARK: - 免责声明
    private func setupDisclaimerBar() {
        disclaimerBar.translatesAutoresizingMaskIntoConstraints = false
        disclaimerBar.text = "Content powered by STEIXUAN. All products and pricing subject to official website terms"
        disclaimerBar.numberOfLines = 2
        disclaimerBar.textAlignment = .center
        disclaimerBar.font = .systemFont(ofSize: 10, weight: .regular)
        disclaimerBar.textColor = UIColor(red: 0.886, green: 0.914, blue: 0.949, alpha: 1)
        disclaimerBar.backgroundColor = UIColor(red: 0.063, green: 0.192, blue: 0.376, alpha: 1)
        disclaimerBar.adjustsFontSizeToFitWidth = true
        disclaimerBar.minimumScaleFactor = 0.75
        disclaimerBar.lineBreakMode = .byTruncatingTail

        let container = UIView()
        container.translatesAutoresizingMaskIntoConstraints = false
        container.backgroundColor = disclaimerBar.backgroundColor
        view.addSubview(container)
        container.addSubview(disclaimerBar)

        let guide = view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            container.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            container.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            container.bottomAnchor.constraint(equalTo: view.bottomAnchor),
            container.topAnchor.constraint(equalTo: disclaimerBar.topAnchor, constant: -4),

            disclaimerBar.leadingAnchor.constraint(equalTo: container.leadingAnchor, constant: 12),
            disclaimerBar.trailingAnchor.constraint(equalTo: container.trailingAnchor, constant: -12),
            disclaimerBar.bottomAnchor.constraint(equalTo: guide.bottomAnchor, constant: -4)
        ])

        webView.bottomAnchor.constraint(equalTo: container.topAnchor).isActive = true
    }

    // MARK: - WKNavigationDelegate
    func webView(_ webView: WKWebView,
                 decidePolicyFor navigationAction: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = navigationAction.request.url else {
            decisionHandler(.allow)
            return
        }
        let scheme = url.scheme?.lowercased() ?? ""
        // http(s) 及站内流程（选配 / 表单 POST / 结账）一律留在 WebView 内
        if scheme == "http" || scheme == "https" || scheme == "about" ||
           scheme == "data" || scheme == "blob" || scheme == "javascript" {
            decisionHandler(.allow)
            return
        }
        // 其余 scheme（支付类 App / 邮件 / 电话）交给系统
        UIApplication.shared.open(url, options: [:], completionHandler: nil)
        decisionHandler(.cancel)
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        // 标题固定为 WatchForge，不跟随网页标题
        title = Self.appTitle
    }

    // MARK: - WKUIDelegate
    /// target=_blank 链接在当前 WebView 内打开，保持单一内容窗口。
    func webView(_ webView: WKWebView,
                 createWebViewWith configuration: WKWebViewConfiguration,
                 for navigationAction: WKNavigationAction,
                 windowFeatures: WKWindowFeatures) -> WKWebView? {
        if navigationAction.targetFrame == nil,
           let url = navigationAction.request.url {
            webView.load(URLRequest(url: url))
        }
        return nil
    }

    /// 保留网页原生 alert / confirm / prompt。
    func webView(_ webView: WKWebView,
                 runJavaScriptAlertPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo,
                 completionHandler: @escaping () -> Void) {
        let alert = UIAlertController(title: Self.appTitle, message: message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler() })
        present(alert, animated: true)
    }

    func webView(_ webView: WKWebView,
                 runJavaScriptConfirmPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo,
                 completionHandler: @escaping (Bool) -> Void) {
        let alert = UIAlertController(title: Self.appTitle, message: message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Cancel", style: .cancel) { _ in completionHandler(false) })
        alert.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler(true) })
        present(alert, animated: true)
    }

    func webView(_ webView: WKWebView,
                 runJavaScriptTextInputPanelWithPrompt prompt: String,
                 defaultText: String?,
                 initiatedByFrame frame: WKFrameInfo,
                 completionHandler: @escaping (String?) -> Void) {
        let alert = UIAlertController(title: Self.appTitle, message: prompt, preferredStyle: .alert)
        alert.addTextField { $0.text = defaultText }
        alert.addAction(UIAlertAction(title: "Cancel", style: .cancel) { _ in completionHandler(nil) })
        alert.addAction(UIAlertAction(title: "OK", style: .default) { _ in
            completionHandler(alert.textFields?.first?.text)
        })
        present(alert, animated: true)
    }

    /// 文件选择（网页内上传控件）。
    func webView(_ webView: WKWebView,
                 runOpenPanelWith parameters: WKOpenPanelParameters,
                 initiatedByFrame frame: WKFrameInfo,
                 completionHandler: @escaping ([URL]?) -> Void) {
        let picker = UIDocumentPickerViewController(forOpeningContentTypes: [.item], asCopy: true)
        picker.allowsMultipleSelection = parameters.allowsMultipleSelection
        picker.modalPresentationStyle = .formSheet
        present(picker, animated: true)
        // 交由系统面板处理；取消时回调 nil
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) {
            completionHandler(nil)
        }
    }
}
