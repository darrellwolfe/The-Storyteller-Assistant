package com.storytellerassistant.mobile

import android.content.Context
import android.content.SharedPreferences
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.IvParameterSpec
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import java.security.KeyStore
import java.util.Base64

class SecureTokenStorage(context: Context) {
    private val sharedPreferences: SharedPreferences = 
        context.getSharedPreferences("cloud_storage_tokens", Context.MODE_PRIVATE)
    
    private val keyStore: KeyStore = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
    
    private fun getOrCreateKey(): SecretKey {
        val existing = keyStore.getEntry("tokens_key", null) as? KeyStore.SecretKeyEntry
        if (existing != null) {
            return existing.secretKey
        }
        
        val spec = KeyGenParameterSpec.Builder(
            "tokens_key",
            KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
        ).apply {
            setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            setKeySize(256)
        }.build()
        
        val generator = KeyGenerator.getInstance(
            KeyProperties.KEY_ALGORITHM_AES,
            "AndroidKeyStore"
        )
        generator.init(spec)
        return generator.generateKey()
    }
    
    fun saveToken(provider: CloudProvider, token: String, expiresAt: Long = 0) {
        val key = getOrCreateKey()
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, key)
        
        val encryptedToken = cipher.doFinal(token.toByteArray())
        val iv = cipher.iv
        
        val encodedToken = Base64.getEncoder().encodeToString(encryptedToken)
        val encodedIv = Base64.getEncoder().encodeToString(iv)
        
        sharedPreferences.edit().apply {
            putString("${provider.id}_token", encodedToken)
            putString("${provider.id}_iv", encodedIv)
            putLong("${provider.id}_expires", expiresAt)
            apply()
        }
    }
    
    fun getToken(provider: CloudProvider): String? {
        val encodedToken = sharedPreferences.getString("${provider.id}_token", null) ?: return null
        val encodedIv = sharedPreferences.getString("${provider.id}_iv", null) ?: return null
        
        return try {
            val key = keyStore.getEntry("tokens_key", null)?.let { 
                (it as KeyStore.SecretKeyEntry).secretKey 
            } ?: return null
            
            val cipher = Cipher.getInstance("AES/GCM/NoPadding")
            val iv = Base64.getDecoder().decode(encodedIv)
            cipher.init(Cipher.DECRYPT_MODE, key, IvParameterSpec(iv))
            
            val decryptedToken = cipher.doFinal(Base64.getDecoder().decode(encodedToken))
            String(decryptedToken)
        } catch (e: Exception) {
            null
        }
    }
    
    fun isTokenExpired(provider: CloudProvider): Boolean {
        val expiresAt = sharedPreferences.getLong("${provider.id}_expires", 0)
        return expiresAt > 0 && System.currentTimeMillis() > expiresAt
    }
    
    fun clearToken(provider: CloudProvider) {
        sharedPreferences.edit().apply {
            remove("${provider.id}_token")
            remove("${provider.id}_iv")
            remove("${provider.id}_expires")
            apply()
        }
    }
    
    fun clearAllTokens() {
        sharedPreferences.edit().clear().apply()
    }
}
