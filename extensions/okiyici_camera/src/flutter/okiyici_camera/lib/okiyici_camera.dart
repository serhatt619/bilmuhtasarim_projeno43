import 'package:flet/flet.dart';
import 'package:flutter/material.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

final CreateControlFactory createControl = (CreateControlArgs args) {
  if (args.control.type != 'okiyici_camera') {
    return null;
  }
  return _CameraPreview(
    key: ValueKey(args.control.id),
    onDetect: (barcode) =>
        args.backend.triggerControlEvent(args.control.id, 'detect', barcode),
  );
};

void ensureInitialized() {}

class _CameraPreview extends StatefulWidget {
  const _CameraPreview({required this.onDetect, super.key});

  final ValueChanged<String> onDetect;

  @override
  State<_CameraPreview> createState() => _CameraPreviewState();
}

class _CameraPreviewState extends State<_CameraPreview> {
  static final _digits = RegExp(r'^[0-9]{4,24}$');
  static const _formats = {
    BarcodeFormat.ean8,
    BarcodeFormat.ean13,
    BarcodeFormat.upcA,
    BarcodeFormat.upcE,
    BarcodeFormat.code39,
    BarcodeFormat.code93,
    BarcodeFormat.code128,
    BarcodeFormat.itf,
    BarcodeFormat.codabar,
  };
  bool _sent = false;

  void _detect(BarcodeCapture capture) {
    if (_sent || !mounted) {
      return;
    }
    for (final barcode in capture.barcodes) {
      final value = barcode.rawValue;
      if (_formats.contains(barcode.format) &&
          value != null &&
          _digits.hasMatch(value)) {
        _sent = true;
        widget.onDetect(value);
        break;
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return AspectRatio(
      aspectRatio: 4 / 3,
      child: ClipRRect(
        borderRadius: BorderRadius.circular(12),
        child: MobileScanner(
          onDetect: _detect,
          errorBuilder: (context, error, child) {
            final message =
                error.errorCode == MobileScannerErrorCode.permissionDenied
                    ? 'Kamera izni verilmedi. Android ayarlarından izin verin '
                        'veya barkodu elle girin.'
                    : 'Kamera açılamadı. Tekrar deneyin veya barkodu elle girin.';
            return Center(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Text(message, textAlign: TextAlign.center),
              ),
            );
          },
        ),
      ),
    );
  }
}
