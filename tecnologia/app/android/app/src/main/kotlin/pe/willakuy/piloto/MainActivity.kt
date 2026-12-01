package pe.willakuy.piloto

import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import java.security.KeyStore
import java.security.MessageDigest
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

class MainActivity : FlutterActivity() {
    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "pe.willakuy.piloto/instalacion")
            .setMethodCallHandler { call, result ->
                val origin = call.argument<String>("origen")
                if (origin.isNullOrBlank()) {
                    result.error("ALMACEN", "No se pudo acceder al almacén seguro.", null)
                    return@setMethodCallHandler
                }
                val id = MessageDigest.getInstance("SHA-256").digest(origin.toByteArray(Charsets.UTF_8))
                    .joinToString("") { "%02x".format(it) }
                val alias = "willakuy_instalacion_$id"
                val prefs = getSharedPreferences("willakuy_instalacion", MODE_PRIVATE)
                try {
                    when (call.method) {
                        "borrar" -> {
                            check(prefs.edit().remove(id).commit())
                            result.success(null)
                        }
                        "leer" -> {
                            val stored = prefs.getString(id, null)
                            if (stored == null) result.success(null)
                            else {
                                try {
                                    val parts = stored.split(":")
                                    check(parts.size == 2)
                                    val cipher = Cipher.getInstance("AES/GCM/NoPadding")
                                    cipher.init(Cipher.DECRYPT_MODE, key(alias),
                                        GCMParameterSpec(128, Base64.decode(parts[0], Base64.NO_WRAP)))
                                    cipher.updateAAD(origin.toByteArray(Charsets.UTF_8))
                                    result.success(String(cipher.doFinal(Base64.decode(parts[1], Base64.NO_WRAP)), Charsets.UTF_8))
                                } catch (_: Exception) {
                                    // Copias restauradas sin la clave: se registra una instalación nueva.
                                    check(prefs.edit().remove(id).commit())
                                    KeyStore.getInstance("AndroidKeyStore").apply { load(null) }.deleteEntry(alias)
                                    result.success(null)
                                }
                            }
                        }
                        "guardar" -> {
                            val token = call.argument<String>("credencial") ?: ""
                            check(Regex("^[A-Za-z0-9_-]{43}$").matches(token))
                            val cipher = Cipher.getInstance("AES/GCM/NoPadding")
                            cipher.init(Cipher.ENCRYPT_MODE, key(alias))
                            cipher.updateAAD(origin.toByteArray(Charsets.UTF_8))
                            val data = Base64.encodeToString(cipher.iv, Base64.NO_WRAP) + ":" +
                                Base64.encodeToString(cipher.doFinal(token.toByteArray(Charsets.UTF_8)), Base64.NO_WRAP)
                            check(prefs.edit().putString(id, data).commit())
                            result.success(null)
                        }
                        else -> result.notImplemented()
                    }
                } catch (_: Exception) {
                    result.error("ALMACEN", "No se pudo acceder al almacén seguro.", null)
                }
            }
    }

    private fun key(alias: String): SecretKey {
        val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (store.getKey(alias, null) as? SecretKey)?.let { return it }
        return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore").apply {
            init(KeyGenParameterSpec.Builder(alias, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setRandomizedEncryptionRequired(true).build())
        }.generateKey()
    }
}
