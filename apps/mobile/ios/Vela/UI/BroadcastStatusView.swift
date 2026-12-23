import ReplayKit
import SwiftUI

/// SwiftUI view wrapping RPSystemBroadcastPickerView and live broadcast indicator.
struct BroadcastStatusView: View {
    let isActive: Bool
    let preferredExtension: String

    var body: some View {
        HStack(spacing: 12) {
            Circle()
                .fill(isActive ? Color.blue : Color.gray)
                .frame(width: 9, height: 9)
            Text(isActive ? "Screen sharing active" : "Ready to share screen")
                .font(.subheadline.weight(.semibold))
            Spacer()
            BroadcastPickerRepresentable(preferredExtension: preferredExtension)
                .frame(width: 36, height: 36)
        }
        .padding(.horizontal, 14)
        .padding(.vertical, 10)
        .background(Color(.secondarySystemBackground))
        .clipShape(RoundedRectangle(cornerRadius: 12))
    }
}

struct BroadcastPickerRepresentable: UIViewRepresentable {
    let preferredExtension: String

    func makeUIView(context: Context) -> RPSystemBroadcastPickerView {
        let view = RPSystemBroadcastPickerView(frame: CGRect(x: 0, y: 0, width: 36, height: 36))
        view.preferredExtension = preferredExtension
        view.showsMicrophoneButton = false
        return view
    }

    func updateUIView(_ uiView: RPSystemBroadcastPickerView, context: Context) {}
}
