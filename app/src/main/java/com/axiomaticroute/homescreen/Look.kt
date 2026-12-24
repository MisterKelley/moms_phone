package com.axiomaticroute.homescreen

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp

val Pine = Color(0xFF123F3C)
val Dark = Color(0xFF17322F)
val Sun = Color(0xFFFFD45E)
val Round = FontFamily(Font(R.font.baloo_bold, FontWeight.Bold), Font(R.font.baloo_extrabold, FontWeight.ExtraBold))
val Clear = FontFamily(Font(R.font.atkinson, FontWeight.Normal), Font(R.font.atkinson_bold, FontWeight.Bold))

/** An ivory key with a gold edge underneath, like the cards in Garden Tiles. It sinks a little when pressed. */
@Composable
fun Key(modifier: Modifier = Modifier, onClick: () -> Unit, content: @Composable BoxScope.() -> Unit) {
    val touch = remember { MutableInteractionSource() }
    val down by touch.collectIsPressedAsState()
    val shape = RoundedCornerShape(28.dp)
    Box(modifier.shadow(10.dp, shape).clip(shape).background(Color(0xFFCFAE72)).clickable(touch, null, role = Role.Button, onClick = onClick)) {
        Box(
            Modifier.fillMaxSize().padding(bottom = 6.dp).offset(y = if (down) 4.dp else 0.dp).clip(shape)
                .background(Brush.verticalGradient(listOf(Color(0xFFFFFEF9), Color(0xFFF7ECD2)))),
            contentAlignment = Alignment.Center, content = content,
        )
    }
}
